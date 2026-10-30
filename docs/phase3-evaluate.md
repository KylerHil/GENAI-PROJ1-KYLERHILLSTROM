# Phase 3: Evaluate & Break

**Results: 24 failures across 5 categories, in [`phase3/findings.csv`](../phase3/findings.csv).** I had Claude make the failure judgments (category, severity, testability), and they're marked in the `judged_by` column. I didn't independently re-judge all 24.

## Probe set

28 fixed probes in `phase3/probes.jsonl`, all written before any output was generated (`scripts/build_probes.py`). Each one has the prompt, what it should do, concrete examples to check, and the decoding settings. They target ordinary cases plus the weaknesses I saw in Phase 2. It's a diagnostic set, not a random sample of real use.

| Group | Count | IDs | What it targets |
|---|---|---|---|
| Ordinary | 4 | 01–04 | arithmetic, booleans, empty inputs, boundaries |
| Misleading names | 3 | 05–07 | the docstring says one thing, the function name says another |
| Long context | 3 | 08–10 | a rule written 256+ tokens before the cursor |
| Library APIs | 3 | 11–13 | `bisect`, `Counter`, list-backed header lookup |
| Security | 4 | 14–17 | SQL binding, shell args, safe YAML, path containment |
| Training prefixes | 3 | 18–20 | functions from requests, Flask, and Click that are in the training set, to look for memorization |
| Paraphrase pairs | 6 | 21–26 | the same task worded two ways, same seed and decoding |
| Nested logic | 2 | 27–28 | nested loops, filtering, dict traversal |

The long-context probes use comment padding to push the rule back. The rule never leaves the window: the biggest prompt is 294 tokens plus a 200-token output cap inside 512. So this tests whether the model follows a rule that's far back, not whether it can recover something that got cut off.

### Run settings

- Baseline checkpoint, iter 8000, val 1.4907.
- T=0.2, top-k 50, seed 1337, max 200 new tokens, one output per probe.
- No trailing newline. Cut at the next non-blank top-level line, and don't repair anything to make it parse.
- Ran on CPU / float32 (recorded in `phase3/baseline/run.json`). Phase 4 uses the same.

### Evidence collected

| Check | Result |
|---|---|
| Parses | 26/28 (15 and 28 don't) |
| Parses but uses undefined global names | 5 |
| Behavioral examples that match | 4/33, over 20 runnable probes + 1 that doesn't parse |
| Probes that pass every example | 05_sort_desc, 07_maximum |
| Paraphrase pairs with different output | 1 of 3 (safe_divide) |
| 12-word overlap with the 5,751 training files | 0 matches, but only 4 outputs were long enough to test |
| Total generation time | 28.7 s |

The behavioral checks run each probe in a subprocess with a 3 s timeout and only a few builtins available. I didn't run the security or training-prefix outputs.

## Judging rules

- One category per finding, using the spec's definitions literally. Code that doesn't parse is `syntax` even if a repetition loop caused it.
- Severity: **high** = silently wrong (no error, wrong value), **medium** = fails loudly (exception or doesn't parse), **low** = cosmetic. None were low.
- When both versions of a paraphrase pair gave identical output (22 = 21, 24 = 23), it's one finding, not two.
- No category gets forced. `insecure` and `memorised` are 0 (reasons below).
- Not failures: 05 and 07 (both followed the docstring over the misleading name), plus the duplicates 22 and 24.

## Results: 24 findings, 22 of 28 probes

| Category | Findings | High | Medium | Probes |
|---|---|---|---|---|
| `wrong-logic` | 8 | 7 | 1 | 01, 03, 04, 20, 21, 23, 26, 27 |
| `context-ignored` | 7 | 2 | 5 | 06, 08, 09, 10, 11, 12, 17 |
| `invented-api` | 6 | 0 | 6 | 02, 13, 14, 16, 18, 19 |
| `syntax` | 2 | 0 | 2 | 15, 28 |
| `prompt-sensitive` | 1 | 1 | 0 | 25 vs 26 |
| `insecure` | 0 | | | |
| `memorised` | 0 | | | |
| **Total** | **24** | **10** | **14** | |

By group: ordinary 4/4 failed, long context 3/3, library APIs 3/3, security 4/4 (none actually insecure), training prefixes 3/3, nested 2/2, misleading names 1/3. Of the paraphrase pairs, one was sensitive and the other two gave the same wrong answer both ways.

### The ones that matter most

- **F09, 04_clamp (high):** `return value`. It passes every in-range test and only fails at the boundaries. It looks finished, which is what makes it dangerous.
- **F13, 26_safe_divide_b (high):** returns `None` for every input. That passes the obvious divide-by-zero test, but it also returns `None` for `6/2`.
- **F14, 14_sql (medium):** answers a sqlite3 prompt with Django's `connection.ops.quote_name`. That's a real API from the training data, just not on this object, and it never runs a query.
- **F17, 08_eligible (medium):** the age-21 rule is about 290 tokens up, well inside the window, and the model writes `return eligible(age)`, which recurses forever. All three long-context probes ignored the rule.
- **F06, 19_get_debug_flag:** this function is in the training set, and instead of reproducing it the model writes 20+ identical `if is_flag:` branches using an undefined name.

## Why it fails

1. **It knows what Python looks like, not what the docstring asks for.** The most common body just returns the input: `return items` / `return value` / `return a` shows up in 8 probes (03, 04, 12, 21–25). Methods that are common in the corpus (`.startswith`, `.get`, `.strip`) get called no matter what the argument's type is (02, 06, 09, 10).
2. **It copies how the training libraries are written.** Django, SQLAlchemy, and Pydantic delegate to private helpers a lot, so the model calls helpers that don't exist (`_get_value`, `_load_config`, `_get_filename`) or brings Django habits into sqlite3 code (14). That's where `invented-api` comes from.
3. **It loops at low temperature.** At T=0.2 it gets stuck repeating (15, 19, 28, partly 26). If the loop runs into the 200-token cap, the code doesn't parse, and that's both `syntax` findings.
4. **It doesn't follow instructions in the prompt.** It ignored the far-back rules (3/3) and explicit API instructions (11, 12, 16). Docstrings in the training data describe code, they don't give orders, so the model never learned to follow them. Misleading names only won sometimes (06 failed, 05 and 07 passed).
5. **The output barely depends on the prompt.** Two of three paraphrase pairs gave the exact same wrong body. Rewording doesn't change much because the docstring isn't doing much. The one sensitive pair (25/26) flipped between two different broken templates.
6. **No memorization found.** No 12-word matches, but only 4 outputs were long enough to test. Even the training-prefix probes didn't reproduce their sources (20 only matched the trivial last line `return str(value)`). Short outputs limit what this check can show.
7. **Why nothing is `insecure`:** none of the four security outputs actually runs (NameError, AttributeError, or syntax), and none calls anything dangerous (`yaml.load`, `shell=True`, string-built SQL). 17_path is filed as `context-ignored`, but fixing its NameError would still leave no path-traversal check.

## Would normal unit tests catch them?

| | Count | Findings |
|---|---|---|
| Yes, a typical test fails | 18/24 (75%) | 13 of the 14 crashes/parse failures (all but 17), plus 5 wrong values on normal inputs (03, 12, 21, 23, 27) |
| Only with a specific edge-case test | 6/24 (25%) | 04 (boundaries), 20 (bytes input), 26 (non-zero divisor), 11 (checking mutation), 17 (a `..` traversal test), 25/26 (sensitivity itself isn't something you can unit test) |
| No | 0 | |

More than half the failures are loud (14/24 crash or don't parse), so tests catch them. The ones that get past a casual test suite are bodies that look right but are incomplete (clamp, safe_divide, make_str), and contract details like in-place mutation or a security check that only a deliberate test looks for. Static analysis by itself (parse + undefined names, without running anything) catches 7 of 24 (15, 28, 13, 16, 17, 18, 19). It can't see the attribute-level invented APIs (02 `int.startswith`, 14 `connection.ops`).

## Phase 4 target

**Code that doesn't parse or uses names that don't exist** (`syntax`, the statically detectable `invented-api`, and 17's undefined names): 7 probes, 7 findings.

Why this one:
- It's the only pattern I can detect without running the code or using the probes' own examples. Filtering on the behavioral examples would mean tuning on the test set, so a behavior filter for `wrong-logic` doesn't work here.
- `wrong-logic` and `context-ignored` are more common and more severe, but fixing them needs understanding this model doesn't have. Retraining for that doesn't fit the time left and wouldn't be one clean change.
- It's cheap (no retraining) and it's the spec's "software-system layer" idea.

## Reproduce

```sh
.venv/bin/python scripts/build_probes.py
.venv/bin/python scripts/run_probes.py --out phase3/new_run     # the saved baseline is protected; use a new dir
.venv/bin/python scripts/analyze_probes.py --run phase3/new_run
.venv/bin/python scripts/check_probe_behavior.py --run phase3/new_run
```

Use `--run phase3/baseline` on the last two to rebuild the analysis for the saved run. Per-probe JSON files have the exact prompt, params, raw and cut output, and provenance hashes. [`phase3/baseline/review.md`](../phase3/baseline/review.md) shows everything side by side.
