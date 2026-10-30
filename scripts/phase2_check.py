"""Run targeted behavioral comparisons against the held-out httpx implementation.

Uses saved completions, never regenerates or assigns accept/edit/reject decisions.
These small checks demonstrate counterexamples; they are not a full correctness suite.
Run: .venv/bin/python scripts/phase2_check.py
"""
import ast
import csv
import importlib
import io
import json
from pathlib import Path
import sys
import textwrap
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "data/raw/httpx"))
import httpx
from httpx import _client, _models, _multipart, _urlparse, _utils


def cases():
    return [
        [("200 response", lambda: httpx.Response(200).is_success)],
        [("identical HTTPS origins", lambda: _client._same_origin(httpx.URL("https://example.com/a"), httpx.URL("https://example.com/b")))],
        [("string header", lambda: _models._normalize_header_value("abc"))],
        [("existing header", lambda: httpx.Headers({"x": "abc"}).get("x"))],
        [("explicit charset", lambda: httpx.Response(200, headers={"content-type": "text/plain; charset=utf-8"}).charset_encoding)],
        [("text filename", lambda: _multipart._guess_content_type("a.txt")), ("no filename", lambda: _multipart._guess_content_type(None))],
        [("relative URL", lambda: str(httpx.URL("https://example.com/a/").join("b")))],
        [("remove existing key", lambda: str(httpx.QueryParams("a=1&b=2").remove("a")))],
        [(repr(v), lambda v=v: _utils.primitive_value_to_str(v)) for v in (True, False, None, 42, "abc")],
        [("HTTP to HTTPS same host", lambda: _client._is_https_redirect(httpx.URL("http://example.com"), httpx.URL("https://example.com")))],
        [("header items", lambda: list(httpx.Headers({"x": "abc"}).items()))],
        [("UTF-8 content", lambda: httpx.Response(200, content=b"abc").encoding)],
        [("no Link header", lambda: httpx.Response(200).links)],
        [("space, empty safe", lambda: _urlparse.percent_encoded("a b", "")), ("slash safe", lambda: _urlparse.percent_encoded("a b/c", "/"))],
        [("existing header", lambda: httpx.Headers({"x": "abc"})["x"])],
        [("HTTPS pattern", lambda: _utils.URLPattern("https://example.com").priority)],
        [("invalid absolute path", lambda: _urlparse.validate_path("relative", True, True)), ("valid absolute path", lambda: _urlparse.validate_path("/ok", True, True))],
        [("dot segments", lambda: _urlparse.normalize_path("/a/../b")), ("trailing slash", lambda: _urlparse.normalize_path("/a/"))],
        [("POST with 302", lambda: _client.BaseClient._redirect_method(object.__new__(_client.BaseClient), httpx.Request("POST", "https://example.com"), httpx.Response(302)))],
        [("three-byte stream", lambda: _utils.peek_filelike_length(io.BytesIO(b"abc")))],
    ]


def observe(call):
    try:
        value = call()
        return {"kind": "value", "type": type(value).__name__, "value": repr(value)}
    except Exception as exc:
        return {"kind": "exception", "type": type(exc).__name__, "message": str(exc)}


def main():
    rows = list(csv.DictReader(io.StringIO((ROOT / "phase2/results.csv").read_text())))
    evidence = []
    for row, probes in zip(rows, cases(), strict=True):
        module_name = row["source_ref"].split(":")[1].removesuffix(".py").replace("/", ".")
        module = importlib.import_module(module_name)
        parts = row["function"].split(".")
        owner = getattr(module, parts[0]) if len(parts) == 2 else module
        name = parts[-1]
        original = vars(owner)[name]
        source = Path(module.__file__).read_text()
        tree = ast.parse(source)
        scope = tree.body if len(parts) == 1 else next(n.body for n in tree.body if isinstance(n, ast.ClassDef) and n.name == parts[0])
        fn = next(n for n in scope if isinstance(n, ast.FunctionDef) and n.name == name)
        header = textwrap.dedent("\n".join(source.splitlines()[fn.lineno-1:fn.body[0].end_lineno]))
        body = (ROOT / "phase2/outputs" / f"{row['id']}.completion.py").read_text()
        # Remove the class indentation while retaining function-body indentation.
        body = "\n".join(line[fn.col_offset:] if line.strip() else line for line in body.split("\n"))
        namespace = dict(module.__dict__)
        record = {"id": row["id"], "checks": []}
        try:
            exec(compile("from __future__ import annotations\n" + header + body, row["id"], "exec"), namespace)
        except SyntaxError as exc:
            record["compile_error"] = str(exc)
            evidence.append(record)
            continue
        replacement = namespace[name]
        if isinstance(original, property):
            replacement = property(replacement)
        for label, call in probes:
            expected = observe(call)
            with patch.object(owner, name, replacement):
                actual = observe(call)
            record["checks"].append({"input": label, "reference": expected, "generated": actual, "matches": expected == actual})
        evidence.append(record)
    result = {"method": "Targeted checks against pinned local httpx; no network calls. Not exhaustive and not user judgments.", "httpx_source": str(Path(httpx.__file__).relative_to(ROOT)), "cases": evidence}
    (ROOT / "phase2/evidence.json").write_text(json.dumps(result, indent=2) + "\n")
    review_path = ROOT / "phase2/review.md"
    review = review_path.read_text().split("\n<!-- behavioral-evidence -->")[0]
    table = ["", "<!-- behavioral-evidence -->", "## Automated behavioral evidence", "",
             "These are targeted counterexamples, not accept/edit/reject judgments or exhaustive tests.", "",
             "| Case | Input | Reference | Generated | Matches |", "|---|---|---|---|---|"]
    def display(outcome):
        return outcome.get("value", outcome["type"])
    for record in evidence:
        if "compile_error" in record:
            table.append(f"| {record['id']} | — | — | SyntaxError | no |")
        for check in record["checks"]:
            table.append(f"| {record['id']} | {check['input']} | `{display(check['reference'])}` | `{display(check['generated'])}` | {'yes' if check['matches'] else 'no'} |")
    review_path.write_text(review + "\n".join(table) + "\n")
    checks = [c for r in evidence for c in r["checks"]]
    print(f"{len(evidence)} cases; {sum('compile_error' in r for r in evidence)} compile errors; {sum(c['matches'] for c in checks)}/{len(checks)} targeted checks match reference")
    for r in evidence:
        print(r["id"], r.get("compile_error", "; ".join(f"{c['input']}: {'match' if c['matches'] else 'DIFF'}" for c in r["checks"])))


if __name__ == "__main__":
    main()
