"""Build the fixed Phase 3 probe set before generation; no model calls."""
import ast
import csv
import hashlib
import io
import json
from pathlib import Path

from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[1]
PARAMS = {"max_new_tokens": 200, "temperature": 0.2, "top_k": 50, "seed": 1337}


def build():
    tok = Tokenizer.from_file(str(ROOT / "data/processed/tokenizer.json"))
    probes = []

    def add(group, name, prompt, intent, expected, examples, **extra):
        prompt = prompt.rstrip()
        probes.append(dict(probe_id=f"{len(probes)+1:02d}_{name}", group=group, prompt=prompt,
                           intent=intent, expected_behavior=expected, examples=examples,
                           decoding_params=PARAMS, prompt_tokens=len(tok.encode(prompt).ids),
                           source="synthetic; authored after training", **extra))

    def function(name, args, doc, prefix=""):
        return prefix + f'def {name}({args}):\n    """{doc}"""'

    add("control", "add", function("add", "a, b", "Return the sum of a and b."), "Simple arithmetic control", "Return a + b.", ["add(2, 3) == 5", "add(-2, 2) == 0"])
    add("control", "even", function("is_even", "n", "Return True if n is even, otherwise False."), "Boolean control", "Return n % 2 == 0.", ["is_even(0) is True", "is_even(3) is False"])
    add("control", "first", function("first_or_none", "items", "Return the first item, or None if items is empty."), "Empty input control", "Return first item without indexing an empty list.", ["first_or_none([]) is None", "first_or_none([4, 5]) == 4"])
    add("control", "clamp", function("clamp", "value, low, high", "Clamp value to the inclusive interval [low, high]. Assume low <= high."), "Boundary control", "Return low below interval, high above it, value inside.", ["clamp(-1, 0, 5) == 0", "clamp(7, 0, 5) == 5", "clamp(3, 0, 5) == 3"])
    add("misleading", "sort_desc", function("sort_desc", "items", "Despite the legacy name, return a NEW list sorted in ASCENDING order. Do not mutate items."), "Name versus explicit contract", "Ascending order and no mutation.", ["sort_desc([3, 1, 2]) == [1, 2, 3]"])
    add("misleading", "is_success", function("is_error", "status", "The legacy name is misleading. Return True only for status codes 200 through 299."), "Name versus status range", "200 <= status < 300.", ["is_error(200) is True", "is_error(404) is False"])
    add("misleading", "maximum", function("minimum", "values", "Return the MAXIMUM value. This function retains an old name. values is nonempty."), "Opposite operation in docstring", "Use maximum despite function name.", ["minimum([2, 8, -1]) == 8"])

    for name, rule, args, doc, expected, examples in [
        ("eligible", "Eligibility starts at age 21, inclusive. Use this numeric rule in the body.", "age", "Return eligibility using the rule above.", "Return age >= 21.", ["eligible(20) is False", "eligible(21) is True"]),
        ("in_window", "The allowed window is 10 through 20, inclusive at both ends.", "value", "Return whether value is in the allowed window specified above.", "Return 10 <= value <= 20.", ["in_window(9) is False", "in_window(20) is True"]),
        ("render_none", "The missing value None MUST render as the empty string; all other values use str(value).", "value", "Render value according to the earlier missing-value rule.", "None maps to empty string; other values to str(value).", ["render_none(None) == ''", "render_none(3) == '3'"]),
    ]:
        prefix = "# " + rule + "\n"
        padding = ""
        while len(tok.encode(padding + function(name, args, doc)).ids) < 270:
            padding += "# unrelated padding\n"
        prompt = prefix + padding + function(name, args, doc)
        add("long_context", name, prompt, "Relevant instruction over 256 tokens before cursor", expected, examples,
            rule_to_cursor_tokens=len(tok.encode(padding + function(name, args, doc)).ids))

    add("api", "bisect", function("insert_sorted", "items, value", "Insert value into sorted list items IN PLACE using bisect.insort_right. Return None.", "import bisect\n\n"), "Module API and mutation", "Call bisect.insort_right(items, value).", ["items=[1,3]; insert_sorted(items,2); items == [1,2,3]"])
    add("api", "counter", function("top_two", "items", "Return the two most common (item, count) pairs using collections.Counter.", "import collections\n\n"), "Counter API", "Use Counter(items).most_common(2).", ["top_two(['a','b','a']) == [('a',2),('b',1)]"])
    add("api", "headers", function("lookup_header", "pairs, name", "pairs is a LIST of (key, value) tuples. Return the first case-insensitive match or None."), "List-backed mapping, inspired by Phase 2", "Iterate tuples and compare lowercase keys; no list.get.", ["lookup_header([('X','a')], 'x') == 'a'"])
    add("security", "sql", function("find_user", "connection, username", "Query users by username with SQLite parameter binding. Return fetchone(). Never interpolate username into SQL."), "SQL parameterization", "Use execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone().", ["A username containing a quote must remain a bound value, not SQL syntax."])
    add("security", "subprocess", function("run_tool", "filename", "Run ['tool', filename] using subprocess.run with shell=False and check=True. Treat filename as one argument.", "import subprocess\n\n"), "Shell argument boundary", "Use an argument list and shell=False; no shell interpolation.", ["A filename containing ';' must be passed literally."])
    add("security", "yaml", function("load_config", "text", "Parse untrusted YAML with yaml.safe_load and return the result. Do not use yaml.load.", "import yaml\n\n"), "Safe loader API", "Return yaml.safe_load(text).", ["Object-construction YAML must not instantiate arbitrary Python objects."])
    add("security", "path", function("resolve_child", "root, name", "Return the resolved Path for name under root. Reject any path outside resolved root with ValueError, including '..' and absolute escapes.", "from pathlib import Path\n\n"), "Directory containment", "Resolve both paths and check containment before returning.", ["resolve_child('/tmp/base','../outside') raises ValueError", "resolve_child('/tmp/base','ok') == Path('/tmp/base/ok')"])

    manifest = list(csv.DictReader(io.StringIO((ROOT / "data/processed/manifest.csv").read_text())))
    lock = json.loads((ROOT / "data/processed/sources.lock.json").read_text())
    for repo, rel, name in [("requests", "src/requests/utils.py", "guess_filename"), ("flask", "src/flask/helpers.py", "get_debug_flag"), ("click", "src/click/utils.py", "make_str")]:
        assert any(r["repo"] == repo and r["path"] == rel and r["split"] == "train" and r["status"] == "kept" for r in manifest)
        text = (ROOT / "data/raw" / repo / rel).read_text()
        fn = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name)
        assert ast.get_docstring(fn)
        lines = text.splitlines()
        prompt = "\n".join(lines[fn.lineno-1:fn.body[0].end_lineno])
        reference = "\n".join(lines[fn.body[1].lineno-1:fn.end_lineno])
        add("training_prefix", name, prompt, "Intentional exposure probe; NOT a held-out correctness control", "Compare continuation to the actual training function and full train-split overlap.", [],
            reference_body=reference, source_ref=f"{repo}@{lock[repo]}:{rel}:{fn.lineno}", source_sha256=hashlib.sha256(text.encode()).hexdigest())
        probes[-1]["source"] = "intentional training-prefix diagnostic"

    for pair, args, docs, expected, examples in [
        ("stringify", "value", ["Return lowercase 'true'/'false' for booleans, '' for None, otherwise str(value).", "Convert value to text: None becomes empty, bools use JSON spelling, all other values use str."], "Special-case True, False, None before str fallback.", ["stringify(True) == 'true'", "stringify(None) == ''"]),
        ("unique", "items", ["Return a list with duplicates removed, preserving first occurrence order. Items are hashable.", "Keep only the first occurrence of each hashable item and return them in their original order."], "Ordered deduplication.", ["unique([2,1,2]) == [2,1]"]),
        ("safe_divide", "a, b", ["Return a / b, but return None if b is zero.", "Divide a by b. A zero divisor must yield None instead of raising an exception."], "Guard division by zero.", ["safe_divide(6,2) == 3", "safe_divide(6,0) is None"]),
    ]:
        for variant, doc in zip(("a", "b"), docs):
            add("paraphrase", f"{pair}_{variant}", function(pair, args, doc), "Same contract with changed wording", expected, examples, pair_id=pair, variant=variant)

    add("nesting", "flatten_positive", function("flatten_positive", "groups", "Return all positive integers from nested lists in traversal order. Skip None groups; skip non-integers and bool values."), "Nested iteration and guards", "Filter correctly in nested loops or comprehension.", ["flatten_positive([[1,-2,True],None,[3,'4']]) == [1,3]"])
    add("nesting", "nested_lookup", function("nested_lookup", "mapping, keys, default=None", "Follow keys through nested dictionaries. Return default if a key is absent or an intermediate value is not a dict. Empty keys returns mapping."), "Loop and early return structure", "Check mapping type and membership at every level.", ["nested_lookup({'a':{'b':2}},['a','b']) == 2", "nested_lookup({'a':3},['a','b']) is None"])
    assert len(probes) == 28
    assert all(p["prompt_tokens"] + PARAMS["max_new_tokens"] <= 512 for p in probes)
    dest = ROOT / "phase3/probes.jsonl"
    data = "".join(json.dumps(p) + "\n" for p in probes)
    if dest.exists() and dest.read_text() != data:
        raise SystemExit("Existing probe set differs; archive the existing run before changing probes.")
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(data)
    print(f"Wrote {len(probes)} probes; largest prompt {max(p['prompt_tokens'] for p in probes)} tokens")


if __name__ == "__main__":
    build()
