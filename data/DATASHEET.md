# Data Sheet — Python Code Corpus

Rebuild the corpus with `.venv/bin/python data/prepare.py`. The config is [`sources.yaml`](sources.yaml).
The build writes `data/processed/`: `train.bin`, `val.bin`, `meta.pkl`, `tokenizer.json`, `stats.json`,
`sources.lock.json` (resolved commits), and `manifest.csv` (one row per file with its keep/drop reason and split).

## Motivation

I wanted a small, permissively licensed Python corpus to train a ~14M-param GPT from scratch. I leaned toward
library and web code I can actually read (HTTP clients and servers, ORMs, CLIs) so I could judge the model's output
by hand. **httpx is held out completely.** I saved it for Phase 2/3 inputs, and it never touches the training data
or the tokenizer.

## Sources (pinned)

Commits are recorded in `data/processed/sources.lock.json` at build time.

| Repo | Ref | License | Train files | Val files | Train MB | % of train bytes |
|---|---|---|---|---|---|---|
| CPython `Lib/` (incl. `Lib/test`) | v3.12.14 | PSF-2.0 | 1,421 | 76 | 26.98 | 32.5 |
| SQLAlchemy | rel_2_1_1 | MIT | 606 | 37 | 19.12 | 23.1 |
| Django | 6.1.1 | BSD-3 | 2,026 | 122 | 18.19 | 21.9 |
| Pydantic | v2.13.5 | MIT | 337 | 22 | 5.10 | 6.2 |
| FastAPI (no `docs_src/`) | 0.141.1 | MIT | 536 | 22 | 3.66 | 4.4 |
| aiohttp | v3.14.3 | Apache-2.0 | 158 | 4 | 2.91 | 3.5 |
| Rich | v15.0.0 | MIT | 185 | 10 | 1.43 | 1.7 |
| urllib3 | 2.8.0 | MIT | 70 | 5 | 1.17 | 1.4 |
| Werkzeug | 3.1.9 | BSD-3 | 115 | 8 | 1.09 | 1.3 |
| Click | 8.5.0 | BSD-3 | 72 | 3 | 0.94 | 1.1 |
| Jinja | 3.1.6 | BSD-3 | 52 | 2 | 0.75 | 0.9 |
| Starlette | 1.7.0 | BSD-3 | 75 | 5 | 0.70 | 0.8 |
| Flask | 3.1.3 | BSD-3 | 67 | 2 | 0.51 | 0.6 |
| requests | v2.34.2 | Apache-2.0 | 31 | 3 | 0.38 | 0.5 |
| **httpx (held out)** | 0.28.1 | BSD-3 | — | — | — | 55 files held out |

Docs directories are excluded everywhere. Tests are **included** (they're real Python and add volume).

## Filtering

Files are processed in this order. Counts cover all repos.

| Step | Rule | Dropped |
|---|---|---|
| Select | `.py` files matching each source's include/exclude globs | — |
| Decode | UTF-8 only; strip BOM; normalize line endings to `\n` | 3 (`not_utf8`) |
| Size | > 1,000,000 bytes | 0 |
| Too short | < 5 non-blank lines (mostly empty `__init__.py` and migrations stubs) | 1,118 |
| Long lines | any line > 1,000 chars (generated tables / data blobs) | 14 |
| Parse | must pass `ast.parse` under Python 3.12 (drops CPython's intentional `badsyntax_*` test files, etc.) | 5 |

## Deduplication

- **Exact dedup:** SHA-256 of the file with trailing whitespace stripped per line. The first occurrence (in sorted order) is kept. **29 dropped.**
- **Held-out leakage guard:** any training-repo file identical to an httpx file is dropped (0 found).
- **Not done:** near-duplicate dedup (e.g., MinHash). Near-duplicates such as similar migrations or test boilerplate remain, which could raise `memorised` failures. This is a candidate Phase 4 data intervention.

## Split

- **By file**, never by token offset, so no file is split across train and val.
- Deterministic: `sha256("1337:<repo>:<path>") < 0.05` → val. The split is per repo, so each repo has about 5% of its files in val.
- Result: **5,751 train files / 321 val files.**

## Tokenization

- Byte-level BPE (HF `tokenizers`), **vocab 8,192**, **trained on the train split only**.
- GPT-2-style byte-level pre-tokenizer, so whitespace and indentation round-trip exactly.
- `<|endoftext|>` (id 0) is appended after every file as a document separator.
- About **3.76 bytes per token** on train.

## Final sizes

| Split | Files | Bytes | Tokens |
|---|---|---|---|
| train | 5,751 | 82.9 MB | 22,065,336 |
| val | 321 | 4.8 MB | 1,288,571 |

## Known limitations and considerations

- **Size vs budget:** 20 × 13.77M params ≈ 275M tokens, which is about **12.5 epochs** over the train split. Repeating the data raises overfitting and memorization risk. The val curve and best-val checkpointing are the guard against this.
- **Domain skew:** CPython, SQLAlchemy, and Django make up about 78% of bytes. Style follows those codebases.
- **Val is in-distribution** (same repos as train). It measures fit, not generalization to new projects. The held-out httpx code tests that.
- **Licensing:** every source is permissive (PSF, MIT, BSD-3, Apache-2.0). The raw code isn't redistributed in this repo; `prepare.py` re-clones it. Model outputs could reproduce licensed snippets verbatim, which is relevant to `memorised` probes. Apache-2.0 and BSD require attribution if code is redistributed.
