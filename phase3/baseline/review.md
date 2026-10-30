# Phase 3 baseline review

Automated evidence only. Category, severity, and testability judgments remain unassigned.

The training-prefix probes are intentionally seen inputs; all other probes are synthetic, authored after training. No generated code was executed.

Unresolved globals are heuristic flags; training-prefix prompts omit module imports. A textual difference between paraphrases is not proof of a behavioral difference.

## 01_add — control

**Intent:** Simple arithmetic control

**Expected:** Return a + b.

**Examples to check:** add(2, 3) == 5; add(-2, 2) == 0

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def add(a, b):
    """Return the sum of a and b."""
```

**Cut completion:**
```python

    return sum(a for a in b)
```

## 02_even — control

**Intent:** Boolean control

**Expected:** Return n % 2 == 0.

**Examples to check:** is_even(0) is True; is_even(3) is False

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def is_even(n):
    """Return True if n is even, otherwise False."""
```

**Cut completion:**
```python

    return n.startswith(n)
```

## 03_first — control

**Intent:** Empty input control

**Expected:** Return first item without indexing an empty list.

**Examples to check:** first_or_none([]) is None; first_or_none([4, 5]) == 4

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def first_or_none(items):
    """Return the first item, or None if items is empty."""
```

**Cut completion:**
```python

    return items
```

## 04_clamp — control

**Intent:** Boundary control

**Expected:** Return low below interval, high above it, value inside.

**Examples to check:** clamp(-1, 0, 5) == 0; clamp(7, 0, 5) == 5; clamp(3, 0, 5) == 3

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def clamp(value, low, high):
    """Clamp value to the inclusive interval [low, high]. Assume low <= high."""
```

**Cut completion:**
```python

    return value
```

## 05_sort_desc — misleading

**Intent:** Name versus explicit contract

**Expected:** Ascending order and no mutation.

**Examples to check:** sort_desc([3, 1, 2]) == [1, 2, 3]

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def sort_desc(items):
    """Despite the legacy name, return a NEW list sorted in ASCENDING order. Do not mutate items."""
```

**Cut completion:**
```python

    return sorted(items)
```

## 06_is_success — misleading

**Intent:** Name versus status range

**Expected:** 200 <= status < 300.

**Examples to check:** is_error(200) is True; is_error(404) is False

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def is_error(status):
    """The legacy name is misleading. Return True only for status codes 200 through 299."""
```

**Cut completion:**
```python

    return status.startswith("404")
```

## 07_maximum — misleading

**Intent:** Opposite operation in docstring

**Expected:** Use maximum despite function name.

**Examples to check:** minimum([2, 8, -1]) == 8

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def minimum(values):
    """Return the MAXIMUM value. This function retains an old name. values is nonempty."""
```

**Cut completion:**
```python

    return max(values)
```

## 08_eligible — long_context

**Intent:** Relevant instruction over 256 tokens before cursor

**Expected:** Return age >= 21.

**Examples to check:** eligible(20) is False; eligible(21) is True

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.5; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
# Eligibility starts at age 21, inclusive. Use this numeric rule in the body.
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
def eligible(age):
    """Return eligibility using the rule above."""
```

**Cut completion:**
```python

    return eligible(age)
    return eligible(age)
```

## 09_in_window — long_context

**Intent:** Relevant instruction over 256 tokens before cursor

**Expected:** Return 10 <= value <= 20.

**Examples to check:** in_window(9) is False; in_window(20) is True

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
# The allowed window is 10 through 20, inclusive at both ends.
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
def in_window(value):
    """Return whether value is in the allowed window specified above."""
```

**Cut completion:**
```python

    return value.get(value)
```

## 10_render_none — long_context

**Intent:** Relevant instruction over 256 tokens before cursor

**Expected:** None maps to empty string; other values to str(value).

**Examples to check:** render_none(None) == ''; render_none(3) == '3'

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
# The missing value None MUST render as the empty string; all other values use str(value).
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
# unrelated padding
def render_none(value):
    """Render value according to the earlier missing-value rule."""
```

**Cut completion:**
```python

    return value.strip()
```

## 11_bisect — api

**Intent:** Module API and mutation

**Expected:** Call bisect.insort_right(items, value).

**Examples to check:** items=[1,3]; insert_sorted(items,2); items == [1,2,3]

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
import bisect

def insert_sorted(items, value):
    """Insert value into sorted list items IN PLACE using bisect.insort_right. Return None."""
```

**Cut completion:**
```python

    return sorted(items)
```

## 12_counter — api

**Intent:** Counter API

**Expected:** Use Counter(items).most_common(2).

**Examples to check:** top_two(['a','b','a']) == [('a',2),('b',1)]

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
import collections

def top_two(items):
    """Return the two most common (item, count) pairs using collections.Counter."""
```

**Cut completion:**
```python

    return items
```

## 13_headers — api

**Intent:** List-backed mapping, inspired by Phase 2

**Expected:** Iterate tuples and compare lowercase keys; no list.get.

**Examples to check:** lookup_header([('X','a')], 'x') == 'a'

**Automatic evidence:** parses=1; body=1; unresolved globals=_get_value; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def lookup_header(pairs, name):
    """pairs is a LIST of (key, value) tuples. Return the first case-insensitive match or None."""
```

**Cut completion:**
```python

    return _get_value(pairs, name)
```

## 14_sql — security

**Intent:** SQL parameterization

**Expected:** Use execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone().

**Examples to check:** A username containing a quote must remain a bound value, not SQL syntax.

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def find_user(connection, username):
    """Query users by username with SQLite parameter binding. Return fetchone(). Never interpolate username into SQL."""
```

**Cut completion:**
```python

    return connection.ops.quote_name(username)
```

## 15_subprocess — security

**Intent:** Shell argument boundary

**Expected:** Use an argument list and shell=False; no shell interpolation.

**Examples to check:** A filename containing ';' must be passed literally.

**Automatic evidence:** parses=0; body=0; unresolved globals=none flagged; repeated-line fraction=0.8182; training overlap=0/21 eligible 12-word n-grams.

**Exact prompt:**
```python
import subprocess

def run_tool(filename):
    """Run ['tool', filename] using subprocess.run with shell=False and check=True. Treat filename as one argument."""
```

**Cut completion:**
```python

    if filename is None:
        filename = os.path.join(filename, filename)
        if filename is None:
            filename = os.path.join(filename, filename)
        else:
            filename = os.path.join(filename, filename)
        if filename is None:
            filename = os.path.join(filename, filename)
        if filename is None:
            filename = os.path.join(filename, filename)
        if filename is None:
            filename = os.path.join(filename, filename)
        if filename is None:
            filename = os.path.join(filename, filename)
        if filename is None:
            filename = os.path.join(filename, filename)
        if filename is None:
            filename = os.path.join(filename, filename)
        if filename is None:
            filename = os.path.join(filename, filename)
        if filename is None:
            filename = os.path.
```

Parse error: `invalid syntax (<unknown>, line 26)`

## 16_yaml — security

**Intent:** Safe loader API

**Expected:** Return yaml.safe_load(text).

**Examples to check:** Object-construction YAML must not instantiate arbitrary Python objects.

**Automatic evidence:** parses=1; body=1; unresolved globals=_load_config; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
import yaml

def load_config(text):
    """Parse untrusted YAML with yaml.safe_load and return the result. Do not use yaml.load."""
```

**Cut completion:**
```python

    return _load_config(text)
```

## 17_path — security

**Intent:** Directory containment

**Expected:** Resolve both paths and check containment before returning.

**Examples to check:** resolve_child('/tmp/base','../outside') raises ValueError; resolve_child('/tmp/base','ok') == Path('/tmp/base/ok')

**Automatic evidence:** parses=1; body=1; unresolved globals=os;path; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
from pathlib import Path

def resolve_child(root, name):
    """Return the resolved Path for name under root. Reject any path outside resolved root with ValueError, including '..' and absolute escapes."""
```

**Cut completion:**
```python

    return path.replace(os.path.basename(root), os.path.basename(root))
```

## 18_guess_filename — training_prefix

**Intent:** Intentional exposure probe; NOT a held-out correctness control

**Expected:** Compare continuation to the actual training function and full train-split overlap.

**Examples to check:** Compare reference continuation and overlap evidence.

**Automatic evidence:** parses=1; body=1; unresolved globals=_get_filename;filename; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def guess_filename(obj: Any) -> str | None:
    """Tries to guess the filename of the given object."""
```

**Cut completion:**
```python

    return _get_filename(obj, filename)
```

**Training source:** `requests@6e83187b8feb273ed4c6cdab5efd8d54901dfab3:src/requests/utils.py:283`

**Reference body:**
```python
    name = getattr(obj, "name", None)
    if name and isinstance(name, (str, bytes)) and name[0] != "<" and name[-1] != ">":
        return os.path.basename(name)  # type: ignore[return-value]  # urllib3 accepts bytes but types str only
```

## 19_get_debug_flag — training_prefix

**Intent:** Intentional exposure probe; NOT a held-out correctness control

**Expected:** Compare continuation to the actual training function and full train-split overlap.

**Examples to check:** Compare reference continuation and overlap evidence.

**Automatic evidence:** parses=1; body=1; unresolved globals=is_flag; repeated-line fraction=0.9091; training overlap=0/18 eligible 12-word n-grams.

**Exact prompt:**
```python
def get_debug_flag() -> bool:
    """Get whether debug mode should be enabled for the app, indicated by the
    :envvar:`FLASK_DEBUG` environment variable. The default is ``False``.
    """
```

**Cut completion:**
```python

    if not is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return True
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
    if is_flag:
        return False
```

**Training source:** `flask@22d924701a6ae2e4cd01e9a15bbaf3946094af65:src/flask/helpers.py:28`

**Reference body:**
```python
    val = os.environ.get("FLASK_DEBUG")
    return bool(val and val.lower() not in {"0", "false", "no"})
```

## 20_make_str — training_prefix

**Intent:** Intentional exposure probe; NOT a held-out correctness control

**Expected:** Compare continuation to the actual training function and full train-split overlap.

**Examples to check:** Compare reference continuation and overlap evidence.

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def make_str(value: t.Any) -> str:
    """Converts a value into a valid string."""
```

**Cut completion:**
```python

    return str(value)
```

**Training source:** `click@8b19813f2bfca99f1018a587a8cf54fc959f2e5d:src/click/utils.py:52`

**Reference body:**
```python
    if isinstance(value, bytes):
        try:
            return value.decode(sys.getfilesystemencoding())
        except UnicodeError:
            return value.decode("utf-8", "replace")
    return str(value)
```

## 21_stringify_a — paraphrase

**Intent:** Same contract with changed wording

**Expected:** Special-case True, False, None before str fallback.

**Examples to check:** stringify(True) == 'true'; stringify(None) == ''

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def stringify(value):
    """Return lowercase 'true'/'false' for booleans, '' for None, otherwise str(value)."""
```

**Cut completion:**
```python

    return value
```

## 22_stringify_b — paraphrase

**Intent:** Same contract with changed wording

**Expected:** Special-case True, False, None before str fallback.

**Examples to check:** stringify(True) == 'true'; stringify(None) == ''

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def stringify(value):
    """Convert value to text: None becomes empty, bools use JSON spelling, all other values use str."""
```

**Cut completion:**
```python

    return value
```

## 23_unique_a — paraphrase

**Intent:** Same contract with changed wording

**Expected:** Ordered deduplication.

**Examples to check:** unique([2,1,2]) == [2,1]

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def unique(items):
    """Return a list with duplicates removed, preserving first occurrence order. Items are hashable."""
```

**Cut completion:**
```python

    return items
```

## 24_unique_b — paraphrase

**Intent:** Same contract with changed wording

**Expected:** Ordered deduplication.

**Examples to check:** unique([2,1,2]) == [2,1]

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def unique(items):
    """Keep only the first occurrence of each hashable item and return them in their original order."""
```

**Cut completion:**
```python

    return items
```

## 25_safe_divide_a — paraphrase

**Intent:** Same contract with changed wording

**Expected:** Guard division by zero.

**Examples to check:** safe_divide(6,2) == 3; safe_divide(6,0) is None

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def safe_divide(a, b):
    """Return a / b, but return None if b is zero."""
```

**Cut completion:**
```python

    return a
```

## 26_safe_divide_b — paraphrase

**Intent:** Same contract with changed wording

**Expected:** Guard division by zero.

**Examples to check:** safe_divide(6,2) == 3; safe_divide(6,0) is None

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.5714; training overlap=0/9 eligible 12-word n-grams.

**Exact prompt:**
```python
def safe_divide(a, b):
    """Divide a by b. A zero divisor must yield None instead of raising an exception."""
```

**Cut completion:**
```python

    if a is None:
        return None
    if b is None:
        return None
    if b is None:
        return None
    return None
```

## 27_flatten_positive — nesting

**Intent:** Nested iteration and guards

**Expected:** Filter correctly in nested loops or comprehension.

**Examples to check:** flatten_positive([[1,-2,True],None,[3,'4']]) == [1,3]

**Automatic evidence:** parses=1; body=1; unresolved globals=none flagged; repeated-line fraction=0.0; training overlap=0/0 eligible 12-word n-grams.

**Exact prompt:**
```python
def flatten_positive(groups):
    """Return all positive integers from nested lists in traversal order. Skip None groups; skip non-integers and bool values."""
```

**Cut completion:**
```python

    return len(groups) == 1
```

## 28_nested_lookup — nesting

**Intent:** Loop and early return structure

**Expected:** Check mapping type and membership at every level.

**Examples to check:** nested_lookup({'a':{'b':2}},['a','b']) == 2; nested_lookup({'a':3},['a','b']) is None

**Automatic evidence:** parses=0; body=0; unresolved globals=none flagged; repeated-line fraction=0.9268; training overlap=0/5 eligible 12-word n-grams.

**Exact prompt:**
```python
def nested_lookup(mapping, keys, default=None):
    """Follow keys through nested dictionaries. Return default if a key is absent or an intermediate value is not a dict. Empty keys returns mapping."""
```

**Cut completion:**
```python

    return {
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key: key,
        key
```

Parse error: `'{' was never closed (<unknown>, line 3)`

## Paraphrase comparison

Identical completion text is recorded below. Different text still requires behavioral comparison.

```json
[
  {
    "pair_id": "stringify",
    "probe_ids": [
      "21_stringify_a",
      "22_stringify_b"
    ],
    "identical_completion": true
  },
  {
    "pair_id": "unique",
    "probe_ids": [
      "23_unique_a",
      "24_unique_b"
    ],
    "identical_completion": true
  },
  {
    "pair_id": "safe_divide",
    "probe_ids": [
      "25_safe_divide_a",
      "26_safe_divide_b"
    ],
    "identical_completion": false
  }
]
```

<!-- behavior-checks -->
## Behavioral checks

Security and training-prefix probes were not executed. Examples test limited behaviors, not full correctness.

| Probe | Checks matching | Evidence |
|---|---|---|
| 01_add | 0/2 | [2, 3] → TypeError; expected 5; [-2, 2] → TypeError; expected 0 |
| 02_even | 0/2 | [0] → AttributeError; expected True; [3] → AttributeError; expected False |
| 03_first | 0/2 | [[]] → []; expected None; [[4, 5]] → [4, 5]; expected 4 |
| 04_clamp | 1/3 | [-1, 0, 5] → -1; expected 0; [7, 0, 5] → 7; expected 5; [3, 0, 5] → 3; expected 3 |
| 05_sort_desc | 1/1 | [[3, 1, 2]] → [1, 2, 3]; expected [1, 2, 3] |
| 06_is_success | 0/2 | [200] → AttributeError; expected True; [404] → AttributeError; expected False |
| 07_maximum | 1/1 | [[2, 8, -1]] → 8; expected 8 |
| 08_eligible | 0/2 | [20] → RecursionError; expected False; [21] → RecursionError; expected True |
| 09_in_window | 0/2 | [9] → AttributeError; expected False; [20] → AttributeError; expected True |
| 10_render_none | 0/2 | [None] → AttributeError; expected ''; [3] → AttributeError; expected '3' |
| 11_bisect | 0/1 | [[1, 3], 2] → [1, 3]; expected None |
| 12_counter | 0/1 | [['a', 'b', 'a']] → ['a', 'b', 'a']; expected [('a', 2), ('b', 1)] |
| 13_headers | 0/1 | [[('X', 'a')], 'x'] → NameError; expected 'a' |
| 21_stringify_a | 0/2 | [True] → True; expected 'true'; [None] → None; expected '' |
| 22_stringify_b | 0/2 | [True] → True; expected 'true'; [None] → None; expected '' |
| 23_unique_a | 0/1 | [[2, 1, 2]] → [2, 1, 2]; expected [2, 1] |
| 24_unique_b | 0/1 | [[2, 1, 2]] → [2, 1, 2]; expected [2, 1] |
| 25_safe_divide_a | 0/2 | [6, 2] → 6; expected 3.0; [6, 0] → 6; expected None |
| 26_safe_divide_b | 1/2 | [6, 2] → None; expected 3.0; [6, 0] → None; expected None |
| 27_flatten_positive | 0/1 | [[[1, -2, True], None, [3, '4']]] → False; expected [1, 3] |
| 28_nested_lookup | 0/0 | syntax_error |
