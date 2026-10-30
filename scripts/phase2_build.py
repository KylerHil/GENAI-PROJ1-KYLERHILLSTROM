"""Phase 2: function-body completion on 20 held-out httpx functions.

    .venv/bin/python scripts/phase2_build.py            # build prompts + generate + review file
    .venv/bin/python scripts/phase2_build.py --no-generate

For each selected function the prompt is the file text up to the end of its docstring
(no trailing newline), trimmed to the last PROMPT_BUDGET tokens at a line boundary.
The model's completion is cut where the function ends (first non-blank line indented
at or left of the `def`). Writes:
    phase2/inputs/NN_<name>.prompt.py      exactly what the model saw
    phase2/inputs/NN_<name>.reference.py   the real body
    phase2/outputs/NN_<name>.raw.txt       untruncated generation
    phase2/outputs/NN_<name>.completion.py truncated body
    phase2/review.md                       side-by-side for judging
    phase2/results.csv                     auto columns filled; decision/note/minutes left for the user
"""

import argparse
import ast
import csv
import json
import io
import warnings
import textwrap
from pathlib import Path

from lm import LM, ROOT

HTTPX = ROOT / "data" / "raw" / "httpx"
OUT = ROOT / "phase2"
PROMPT_BUDGET = 300
DECODING = {"max_new_tokens": 200, "temperature": 0.2, "top_k": 50, "seed": 1337}

# (bucket, file, qualified name). Chosen for variety; near-duplicates (sync/async pairs,
# get/put/post wrappers) excluded. Buckets by body length excluding the docstring.
SELECTION = [
    ("short", "httpx/_models.py", "Response.is_success"),
    ("short", "httpx/_client.py", "_same_origin"),
    ("short", "httpx/_models.py", "_normalize_header_value"),
    ("short", "httpx/_models.py", "Headers.get"),
    ("short", "httpx/_models.py", "Response.charset_encoding"),
    ("short", "httpx/_multipart.py", "_guess_content_type"),
    ("short", "httpx/_urls.py", "URL.join"),
    ("short", "httpx/_urls.py", "QueryParams.remove"),
    ("medium", "httpx/_utils.py", "primitive_value_to_str"),
    ("medium", "httpx/_client.py", "_is_https_redirect"),
    ("medium", "httpx/_models.py", "Headers.items"),
    ("medium", "httpx/_models.py", "Response.encoding"),
    ("medium", "httpx/_models.py", "Response.links"),
    ("medium", "httpx/_urlparse.py", "percent_encoded"),
    ("medium", "httpx/_models.py", "Headers.__getitem__"),
    ("medium", "httpx/_utils.py", "URLPattern.priority"),
    ("long", "httpx/_urlparse.py", "validate_path"),
    ("long", "httpx/_urlparse.py", "normalize_path"),
    ("long", "httpx/_client.py", "BaseClient._redirect_method"),
    ("long", "httpx/_utils.py", "peek_filelike_length"),
]


def find_function(tree, qualname):
    """First (i.e. getter, for properties) function matching Class.name or name."""
    parts = qualname.split(".")
    scope = tree.body
    for cls_name in parts[:-1]:
        scope = next(n for n in scope if isinstance(n, ast.ClassDef) and n.name == cls_name).body
    return next(n for n in scope if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == parts[-1])


def trim_to_budget(tok, text, budget):
    """Drop whole leading lines until the prompt fits in `budget` tokens."""
    lines = text.split("\n")
    while len(lines) > 1 and len(tok.encode("\n".join(lines)).ids) > budget:
        lines.pop(0)
    return "\n".join(lines)


def truncate_at_function_end(completion, def_indent):
    kept = []
    for ln in completion.split("\n"):
        if ln.strip() and kept and (len(ln) - len(ln.lstrip())) <= def_indent:
            break
        kept.append(ln)
    return "\n".join(kept).rstrip()


def parses(def_src):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ast.parse(def_src)
        return True
    except SyntaxError:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default=str(ROOT / "results" / "baseline" / "ckpt.pt"))
    ap.add_argument("--no-generate", action="store_true")
    args = ap.parse_args()
    results = OUT / "results.csv"
    old = {r["id"]: r for r in csv.DictReader(io.StringIO(results.read_text()))} if results.exists() else {}
    if not args.no_generate and any(r.get(k) for r in old.values()
                                    for k in ("decision", "note", "minutes_to_check")):
        ap.error("Existing judgments found. Archive this phase2 directory before generating a new run.")

    (OUT / "inputs").mkdir(parents=True, exist_ok=True)
    (OUT / "outputs").mkdir(parents=True, exist_ok=True)
    lock = json.loads((ROOT / "data" / "processed" / "sources.lock.json").read_text())["httpx"]
    lm = None if args.no_generate else LM(args.ckpt)
    tok = lm.tok if lm else __import__("tokenizers").Tokenizer.from_file(str(ROOT / "data" / "processed" / "tokenizer.json"))

    # Validate the entire cached run before writing anything. Older prompt files
    # contain one extra newline; accept only that known serialization difference.
    if args.no_generate:
        for i, (_, rel, qualname) in enumerate(SELECTION, 1):
            src = (HTTPX / rel).read_text()
            fn = find_function(ast.parse(src), qualname)
            prompt = trim_to_budget(tok, "\n".join(src.split("\n")[:fn.body[0].end_lineno]), PROMPT_BUDGET)
            fid = f"{i:02d}_{qualname.replace('.', '_')}"
            saved = OUT / "inputs" / f"{fid}.prompt.py"
            if not saved.exists() or saved.read_text() not in (prompt, prompt + "\n"):
                ap.error(f"{fid}: cached prompt does not match; archive the old run before regeneration")
            if not (OUT / "outputs" / f"{fid}.raw.txt").exists():
                ap.error(f"{fid}: missing raw output; cannot rebuild cached results")

    rows, review = [], ["# Phase 2 review — function-body completion (baseline model)", "",
                        f"Decoding: {DECODING}; prompt = last ≤{PROMPT_BUDGET} tokens of the file up to the end of the docstring "
                        "(no trailing newline); completion cut where the function ends.", "",
                        "Judge each as **accept** (as-is), **edit** (accept after small edits), or **reject**, "
                        "using the rubric in docs/phase2-use.md, then fill `decision`, `note`, `minutes_to_check` in phase2/results.csv.", ""]
    for i, (bucket, rel, qualname) in enumerate(SELECTION, 1):
        src = (HTTPX / rel).read_text()
        lines = src.split("\n")
        fn = find_function(ast.parse(src), qualname)
        doc_end = fn.body[0].end_lineno          # docstring statement's last line (1-based)
        body_start, body_end = fn.body[1].lineno, fn.body[-1].end_lineno
        def_indent = fn.col_offset
        prefix = "\n".join(lines[:doc_end])      # ends right after the closing quotes
        prompt = trim_to_budget(tok, prefix, PROMPT_BUDGET)
        reference = "\n".join(lines[body_start - 1:body_end])
        fid = f"{i:02d}_{qualname.replace('.', '_')}"
        (OUT / "inputs" / f"{fid}.prompt.py").write_text(prompt)
        (OUT / "inputs" / f"{fid}.reference.py").write_text(reference + "\n")

        row = {"id": fid, "bucket": bucket, "source_ref": f"httpx@{lock[:10]}:{rel}:{fn.lineno}", "function": qualname,
               "prompt_tokens": len(tok.encode(prompt).ids), "ref_body_lines": body_end - body_start + 1}
        if lm or args.no_generate:
            raw = lm.complete(prompt, **DECODING) if lm else (OUT / "outputs" / f"{fid}.raw.txt").read_text()
            completion = truncate_at_function_end(raw, def_indent)
            (OUT / "outputs" / f"{fid}.raw.txt").write_text(raw)
            (OUT / "outputs" / f"{fid}.completion.py").write_text(completion + "\n")
            def_src = "\n".join(lines[fn.lineno - 1 - len(fn.decorator_list):doc_end]) + completion
            gen_lines = [ln for ln in completion.split("\n") if ln.strip()]
            row.update({"gen_body_lines": len(gen_lines),
                        "parses": int(parses(textwrap.dedent(def_src))),
                        "empty": int(not gen_lines)})
            header = "\n".join(lines[fn.lineno - 1 - len(fn.decorator_list):doc_end])
            review += [f"## {fid} ({bucket}) — `{qualname}`", "", f"Source: `{row['source_ref']}` · prompt {row['prompt_tokens']} tokens · "
                       f"parses: {'yes' if row['parses'] else '**no**'}", "",
                       "**Signature + docstring (end of prompt):**", "```python", header, "```", "",
                       "**Model body:**", "```python", completion or "# (empty — model ended the function immediately)", "```", "",
                       "**Real body:**", "```python", reference, "```", ""]
        row.update({"decision": "", "note": "", "minutes_to_check": ""})
        rows.append(row)

    fields = ["id", "bucket", "source_ref", "function", "prompt_tokens", "ref_body_lines", "gen_body_lines", "parses",
              "empty", "decision", "note", "minutes_to_check"]
    if old:  # only cached runs may preserve existing judgments
        for r in rows:
            for k in ("decision", "note", "minutes_to_check"):
                r[k] = old.get(r["id"], {}).get(k, "")
    with open(results, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    if lm or args.no_generate:
        (OUT / "review.md").write_text("\n".join(review))
        print(f"parses: {sum(r['parses'] for r in rows)}/{len(rows)}, empty: {sum(r['empty'] for r in rows)}")
    print(f"wrote {results}")


if __name__ == "__main__":
    main()
