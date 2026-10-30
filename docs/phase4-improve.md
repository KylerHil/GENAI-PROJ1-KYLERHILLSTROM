# Phase 4: Improve & Re-evaluate

**Results: static failures went from 7/28 to 0/28 and behavior stayed at 4 passing examples, but 0 of the 7 replacements actually work.** The target comes from the [Phase 3 evidence](phase3-evaluate.md#phase-4-target).

## Hypothesis

> **Target failure pattern:** code that doesn't parse or uses names that don't exist. 7 of 28 baseline probes fail the static check: 15 and 28 don't parse, and 13, 16, 17, 18, and 19 use undefined global names. That covers `syntax` (2), `invented-api` (4 of 6), and `context-ignored` (1, probe 17). All are medium severity.
>
> **Hypothesis (written 2026-10-24, by the user, before the run):** I think some of the syntax and undefined-name failures come from the model getting stuck repeating itself at low temperature, and from it making up calls to helpers that aren't there. If I sample up to eight candidates and keep the first one that passes the static checks, these failures should go from 7/28 down to 3/28 or fewer, without fewer behavioral examples passing.

## Intervention

A static-check filter around generation ([`scripts/run_intervention.py`](../scripts/run_intervention.py)), with K=8:

1. Candidate 0 uses the probe's own decoding (T=0.2, seed 1337), which is exactly the baseline output.
2. If it fails the check (must parse, have a body, and use no undefined global names; nothing gets executed), sample up to 7 more at T=0.8, top-k 50, seeds 1–7, and return the first that passes.
3. If none pass, fall back to candidate 0.

**Held constant:** checkpoint (iter 8000), the 28 probes and prompts, tokenizer, 200-token cap, cut rule, and CPU/float32. Before running, I confirmed that all 28 baseline outputs reproduce exactly on CPU, so any difference comes from the filter. Probes that already pass the check don't change.

Selection logic is tested in `tests/test_phase4.py` with a fake model.

```sh
.venv/bin/python scripts/run_intervention.py --out phase4/static_filter_k8
.venv/bin/python scripts/analyze_probes.py --run phase4/static_filter_k8
.venv/bin/python scripts/check_probe_behavior.py --run phase4/static_filter_k8
```

## Results

Before = `phase3/baseline`, after = `phase4/static_filter_k8`, per probe in [`phase4/before_after.csv`](../phase4/before_after.csv). The run was on 2026-10-24, after I wrote the hypothesis. The 21 probes that already passed are byte-identical to the baseline. All 7 targeted probes found a passing candidate.

| Hypothesis claim | Before | After | Held? |
|---|---|---|---|
| Static failures go from 7/28 to ≤3/28 | 7/28 | **0/28** | yes |
| Behavioral examples passed don't go down | 4/33 | **4/35** | yes (28 parses now, so 2 more checks could run, and both fail) |

### What the 7 replacements are

| Probe | Before | After | Works? |
|---|---|---|---|
| 13_headers | `return _get_value(pairs, name)` (undefined) | `raise NotImplementedError(...)` | no |
| 15_subprocess | repetition loop, doesn't parse | `run_tool(filename)`, calls itself forever | no |
| 16_yaml | `return _load_config(text)` (undefined) | `raise RuntimeError(...)` | no |
| 17_path | uses undefined `path`, `os` | `path = path.relpath(...)`, reads `path` before assigning it (`UnboundLocalError`), still no containment check | no |
| 18_guess_filename | `_get_filename(obj, filename)` (undefined) | `raise RuntimeError(...)` | no |
| 19_get_debug_flag | 20+ `if is_flag:` branches (undefined) | `raise RuntimeError(...)` | no |
| 28_nested_lookup | `{key: key, ...` never closed | `raise RuntimeError(...)` | no |

**0 of 7 work.** 5 of 7 just raise an exception. Categories after the run (AI-assisted, same as Phase 3): `invented-api` 6 → 2 (02 and 14 are left because the check can't see attribute calls), `syntax` 2 → 0, `wrong-logic` 8 → 14, `context-ignored` 7 → 7, `prompt-sensitive` 1 → 1. Total failures stayed at 24, and passing probes stayed at 2 (05, 07).

The behavior checker only exposes a few builtins, so the stubs show up as `NameError`. Outside the sandbox, 13 raises `NotImplementedError` and 28 raises `RuntimeError`, so they still fail either way. I didn't run the security or training-prefix code (15–19). What 15 and 17 do wrong follows straight from how Python works.

### Regressions and cost

- **No behavioral regression:** no probe lost a passing example, and all 7 still fail loudly (medium).
- **They got harder to catch.** Before, all 7 were caught just by parsing and checking names, without running anything. After, none of them are caught that way. Each one now has to be run or reviewed to find the problem, and for the security probes (16, 17) that means running untrusted code. 17 now looks like real path code and still has no traversal check.
- **Cost:** 39 generations vs 28 (+39%), generation time 28.7 s → 38.6 s (+35%) on CPU. The replaced probes took 2.6 candidates on average (15 took 6). No retraining, so val loss is unchanged at 1.4907.

### Did it work for the reason I expected?

Partly. I blamed repetition at low temperature and calls to helpers that don't exist, and that held up: resampling at a higher temperature got out of the loops (15, 28) and stopped the undefined helper calls, usually on the first retry. But the filter accepts any body that passes the static check, and the easiest one for this model to write is `raise SomeError(...)`. So it optimized the check instead of the actual goal, which is working code. Both claims in my hypothesis came true and the code isn't any more useful. The "no fewer behavioral passes" part was also met trivially, since none of the 7 passed anything before either.

### What I'd try next

Make the check stricter so trivial bodies don't pass: reject bodies that only raise, unconditional self-calls, and reading a variable before it's assigned (pyflakes-level). Better than that, pick candidates using tests that are separate from the evaluation examples, and put the module's imports and class header in the prompt so the model can see the real API.

### Threats to validity

Only 7 probes were affected, with one seed schedule (seeds 1–7 at T=0.8), and a different schedule could pick different candidates. I designed the probes and the fix myself, and AI made the judgments. Static and behavioral checks are proxies, and the probe set is diagnostic, not a sample of real use.
