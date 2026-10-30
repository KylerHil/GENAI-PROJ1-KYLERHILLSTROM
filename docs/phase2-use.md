# Phase 2: Use

**Results: 0 accept / 3 edit / 17 reject.** I had Codex make the 20 accept/edit/reject calls, based on its own read plus executable checks. Every note in `phase2/results.csv` is labeled `AI-assisted`. I didn't independently re-judge all 20 or time how long each one took to check.

## Task

**Function-body completion.** The model gets the file up to the end of a function's docstring and writes the body. I picked this task because:
- it's about the best a small next-token model can do
- it's easy to compare against the real function
- the output can be checked with `ast.parse` and tests, which sets up Phase 4

## Inputs

20 functions from **httpx 0.28.1**, which was held out of training and the tokenizer. I picked them for variety out of the 155 functions that have docstrings: 8 short (≤5 body lines), 8 medium (6–15), and 4 long (16–20). I skipped near-duplicates like sync/async pairs and the `get`/`put`/`post` wrappers. The list is `SELECTION` in [`scripts/phase2_build.py`](../scripts/phase2_build.py).

| Setting | Value | Why |
|---|---|---|
| Model | baseline `results/baseline/ckpt.pt` (iter 8000, val 1.491) | the Phase 1 model |
| Prompt | file text up to the closing quotes of the docstring, no trailing newline, trimmed to the last ≤300 tokens at a line break | that's where the cursor is after you write a docstring; avoids the Phase 1 newline bug; leaves room for 200 new tokens in the 512 context |
| Decoding | T=0.2, top-k 50, seed 1337, max 200 new tokens, one suggestion | low temperature like a code-completion tool |
| Stop | cut at the first non-blank line indented at or left of the `def` | like an editor suggestion ending at the end of the block |

With a 300-token window, most prompts don't include the module's imports or the class header. The model only sees nearby code.

## Rubric

| Decision | Meaning |
|---|---|
| Accept as-is | Parses and does what the real function does |
| Accept after editing | Right approach, fixable with small edits (under ~25% of lines, or under 2 minutes) |
| Reject | Wrong approach, doesn't parse past a quick fix, or faster to write from scratch |

## Results

| Outcome | Count |
|---|---|
| Accept as-is | 0 |
| Accept after editing | 3 |
| Reject | 17 |

19/20 completions parse, none are empty. `scripts/phase2_check.py` swaps each completion into the local httpx source one at a time and compares it to the real function on targeted inputs (no network calls). **4 of 27 checks match.** Every runnable completion fails at least one check. I picked the checks after reading the outputs to expose specific bugs, so 4/27 isn't an accuracy number. Details are in `phase2/evidence.json` and at the bottom of [`phase2/review.md`](../phase2/review.md).

The proposed fixes for the 3 edits are in `phase2/edits/`. The original outputs aren't modified.

### Best: 01 `Response.is_success` (edit)

The model wrote `return self.is_success`, so the property calls itself until it hits `RecursionError`. The one-line shape is right, though, and changing the target to `codes.is_success(self.status_code)` fixes it. It's the best by size of the fix, not because it worked.

### Worst: 10 `_is_https_redirect` (reject)

The real function compares host, scheme, and port to detect an HTTP→HTTPS upgrade. The model just repeats `location is None` checks until it hits the 200-token cap and ends on a bare `if`, so it doesn't parse.

### Near-miss: 09 `primitive_value_to_str` (edit)

`return str(value)` looks right and matches on `42` and `"abc"`. But it gives `"True"`, `"False"`, and `"None"` where the docstring asks for `"true"`, `"false"`, and `""`. A happy-path test would pass it. You'd only catch it by reading the docstring.

### Other patterns

- **04 `Headers.get`:** `self._list.get(key, default)` looks like a dict lookup, but `_list` is a list, so it raises `AttributeError`.
- **01 and 19:** both call themselves (the property returns itself, the redirect method calls itself with the same args).

### Was it useful?

Not really as a time-saver. It was closest on one-line bodies that just delegate to something else, where the shape was right and only the target was wrong. For anything with real logic, checking and fixing the suggestion took longer than writing the function from the docstring, since every output that looked right still needed edge cases checked. The outputs were more useful as evidence of what the model gets wrong, and several of them became Phase 3 probes (dict methods on a list field, recursive properties, bool/None to string, repetition at the token cap). I didn't time anything, so this is a judgment, not a measured speedup.

## Reproduce

```sh
.venv/bin/python scripts/phase2_build.py --no-generate   # rebuild review + metrics from saved outputs
.venv/bin/python scripts/phase2_check.py                 # behavioral checks
```

`scripts/phase2_build.py` without `--no-generate` samples a new run. It refuses to run if any judgments are filled in.
