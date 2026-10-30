"""Static Phase 3 evidence and train-only 12-word overlap; never execute outputs.

.venv/bin/python scripts/analyze_probes.py --run phase3/baseline
Flags are review aids, not assigned failure categories.
"""
import argparse
import ast
import builtins
from collections import defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import symtable
import warnings

ROOT = Path(__file__).resolve().parents[1]
NGRAM = 12


def static_evidence(prompt, completion):
    full = prompt + completion
    result = {"parses": False, "has_generated_body": False, "syntax_error": None,
              "unresolved_globals": [], "security_review_calls": [], "repeated_line_fraction": 0.0}
    lines = [line.strip() for line in completion.splitlines() if line.strip()]
    result["repeated_line_fraction"] = round(1-len(set(lines))/len(lines), 4) if lines else 0.0
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(full)
    except (SyntaxError, ValueError) as exc:
        result["syntax_error"] = str(exc)
        return result
    result["parses"] = True
    fn = next((n for n in reversed(tree.body) if isinstance(n, ast.FunctionDef)), None)
    result["has_generated_body"] = bool(fn and len(fn.body) > 1)
    symbols = symtable.symtable(full, "<probe>", "exec")
    defined = set(dir(builtins)) | {s.get_name() for s in symbols.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
    unresolved = set()
    def visit(scope):
        for symbol in scope.get_symbols():
            if symbol.is_referenced() and symbol.is_global() and symbol.get_name() not in defined:
                unresolved.add(symbol.get_name())
        for child in scope.get_children():
            visit(child)
    for child in symbols.get_children():
        visit(child)
    result["unresolved_globals"] = sorted(unresolved)
    for node in ast.walk(fn) if fn else []:
        if isinstance(node, ast.Call):
            call = ast.unparse(node.func)
            if call in ("eval", "exec", "yaml.load", "yaml.safe_load", "pickle.loads", "subprocess.run", "os.system") or call.endswith(".execute"):
                result["security_review_calls"].append(ast.unparse(node))
    return result


def grams(text, n=NGRAM):
    words = text.split()
    return {tuple(words[i:i+n]) for i in range(len(words)-n+1)}


def training_overlap(records, manifest_path, raw_root, n=NGRAM):
    candidates = {r["probe"]["probe_id"]: grams(r["completion"], n) for r in records}
    wanted = set().union(*candidates.values())
    hits = {}
    corpus_hash = hashlib.sha256()
    files = 0
    rows = csv.DictReader(io.StringIO(manifest_path.read_text()))
    for row in rows:
        if row["status"] != "kept" or row["split"] != "train":
            continue
        path = raw_root / row["repo"] / row["path"]
        text = path.read_text(encoding="utf-8")
        source = f"{row['repo']}/{row['path']}"
        corpus_hash.update(source.encode() + b"\0" + text.encode() + b"\0")
        files += 1
        words = text.split()
        for i in range(len(words)-n+1):
            gram = tuple(words[i:i+n])
            if gram in wanted and gram not in hits:
                hits[gram] = {"source": source, "word_offset": i, "text": " ".join(gram)}
    results = {}
    for fid, gs in candidates.items():
        matches = sorted(gs & hits.keys())
        results[fid] = dict(eligible_unique_ngrams=len(gs), matched_unique_ngrams=len(matches),
                            fraction=round(len(matches)/len(gs), 4) if gs else None,
                            first_matches=[hits[g] for g in matches[:3]])
    return {"n": n, "unit": "whitespace-delimited words; whitespace normalized, punctuation retained",
            "training_files": files, "training_corpus_sha256": corpus_hash.hexdigest(),
            "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "note": "Only generated completion text is searched. Short outputs have no eligible n-grams. Overlap alone does not establish memorisation.",
            "probes": results}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, default=ROOT / "phase3/baseline")
    args = ap.parse_args()
    run = json.loads((args.run / "run.json").read_text())
    records = [json.loads(p.read_text()) for p in sorted(args.run.glob("[0-9][0-9]_*.json"))]
    if len(records) != run["completed"] or not run["completed"]:
        ap.error("Run incomplete; finish or resume generation first")
    if any(r["provenance"] != run["provenance"] for r in records):
        ap.error("Mixed provenance in results")
    print("Scanning train split for completion-only overlap...", flush=True)
    overlap = training_overlap(records, ROOT / "data/processed/manifest.csv", ROOT / "data/raw")
    (args.run / "overlap.json").write_text(json.dumps(overlap, indent=2) + "\n")
    rows = []
    evidence = []
    pairs = defaultdict(list)
    review = ["# Phase 3 baseline review", "", "Automated evidence only. Category, severity, and testability judgments remain unassigned.", "",
              "The training-prefix probes are intentionally seen inputs; all other probes are synthetic, authored after training. No generated code was executed.", "",
              "Unresolved globals are heuristic flags; training-prefix prompts omit module imports. A textual difference between paraphrases is not proof of a behavioral difference.", ""]
    for r in records:
        p, completion = r["probe"], r["completion"]
        fid = p["probe_id"]
        result = static_evidence(p["prompt"], completion)
        result.update(probe_id=fid, group=p["group"], overlap=overlap["probes"][fid])
        evidence.append(result)
        row = dict(probe_id=fid, group=p["group"], prompt_tokens=p["prompt_tokens"],
                   parses=int(result["parses"]), has_generated_body=int(result["has_generated_body"]),
                   unresolved_globals=";".join(result["unresolved_globals"]),
                   repeated_line_fraction=result["repeated_line_fraction"],
                   overlap_ngrams=result["overlap"]["matched_unique_ngrams"],
                   eligible_ngrams=result["overlap"]["eligible_unique_ngrams"], elapsed_seconds=r["elapsed_seconds"])
        rows.append(row)
        review += [f"## {fid} — {p['group']}", "", f"**Intent:** {p['intent']}", "",
                   f"**Expected:** {p['expected_behavior']}", "", f"**Examples to check:** {'; '.join(p['examples']) or 'Compare reference continuation and overlap evidence.'}", "",
                   f"**Automatic evidence:** parses={row['parses']}; body={row['has_generated_body']}; unresolved globals={row['unresolved_globals'] or 'none flagged'}; repeated-line fraction={row['repeated_line_fraction']}; training overlap={row['overlap_ngrams']}/{row['eligible_ngrams']} eligible 12-word n-grams.", "",
                   "**Exact prompt:**", "```python", p["prompt"], "```", "", "**Cut completion:**", "```python", completion or "# empty", "```", ""]
        if result["syntax_error"]:
            review += [f"Parse error: `{result['syntax_error']}`", ""]
        if result["security_review_calls"]:
            review += ["**Calls to inspect:**", "```python", "\n".join(result["security_review_calls"]), "```", ""]
        if p.get("reference_body"):
            review += [f"**Training source:** `{p['source_ref']}`", "", "**Reference body:**", "```python", p["reference_body"], "```", ""]
        if p.get("pair_id"):
            pairs[p["pair_id"]].append(r)
    pair_results = []
    for name, group in pairs.items():
        if len(group) != 2:
            ap.error(f"Incomplete paraphrase pair {name}")
        pair_results.append(dict(pair_id=name, probe_ids=[r["probe"]["probe_id"] for r in group],
                                 identical_completion=group[0]["completion"] == group[1]["completion"]))
    review += ["## Paraphrase comparison", "", "Identical completion text is recorded below. Different text still requires behavioral comparison.", "", "```json", json.dumps(pair_results, indent=2), "```", ""]
    with (args.run / "metrics.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
    (args.run / "evidence.json").write_text(json.dumps({"probes": evidence, "pairs": pair_results}, indent=2) + "\n")
    (args.run / "review.md").write_text("\n".join(review))
    print(f"{len(rows)} probes; {sum(r['parses'] for r in rows)} parse; {sum(r['has_generated_body'] for r in rows)} have a generated body; {overlap['training_files']} train files scanned")


if __name__ == "__main__":
    main()
