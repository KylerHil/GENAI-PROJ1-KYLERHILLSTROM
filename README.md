# CS 5090 Project 1: Build and Evaluate a Small Code LM

I trained a small GPT-style Python model from scratch with [nanoGPT](https://github.com/karpathy/nanoGPT), used it on a software engineering task, probed how it fails, and tried one fix based on that. What I did and found in each phase is in [`docs/`](docs/README.md).

| Phase | Result | Details |
|---|---|---|
| 1. Build | Baseline val 1.4907, no-position-embedding ablation 1.5451 | [docs/phase1-build.md](docs/phase1-build.md) |
| 2. Use | 0 accept / 3 edit / 17 reject (AI-assisted judgments) | [docs/phase2-use.md](docs/phase2-use.md) |
| 3. Evaluate | 24 failures across 5 categories | [docs/phase3-evaluate.md](docs/phase3-evaluate.md) |
| 4. Improve | Static failures 7 → 0, behavior unchanged, 0/7 replacements work | [docs/phase4-improve.md](docs/phase4-improve.md) |

The final report is submitted separately.

## Setup

You need Python 3.12, [uv](https://docs.astral.sh/uv/), git, and about 1.5 GB of disk. Everything was run on an Apple M5 Max (PyTorch MPS, bf16).

```sh
git clone git@github.com:KylerHil/GENAI-PROJ1-KYLERHILLSTROM.git && cd GENAI-PROJ1-KYLERHILLSTROM
uv sync    # installs from uv.lock (torch 2.14.0, tokenizers 0.23.2, numpy 2.5.3, ...)
```

nanoGPT is vendored in [`nanogpt/`](nanogpt/) from upstream commit `3adf61e`. My changes (MPS autocast, CSV loss logs, a position-embedding switch) are listed in [`nanogpt/VENDORED.md`](nanogpt/VENDORED.md) and marked `[cs5090]` in the code.

Run everything from the repo root.

## 1. Rebuild the dataset (~1 min)

```sh
.venv/bin/python data/prepare.py
```

This clones 15 permissively licensed repos at the tags in [`data/sources.yaml`](data/sources.yaml), filters, dedups, splits by file (95/5), trains an 8,192-token BPE on the train split only, and writes `data/processed/`. httpx is held out of training and the tokenizer for Phases 2 and 3.

You should get **22,065,336 train / 1,288,571 val tokens**. Compare against the committed `data/processed/stats.json`, `manifest.csv`, and `sources.lock.json`. The data choices are in [`data/DATASHEET.md`](data/DATASHEET.md).

## 2. Train the baseline and ablation (~52 min each on an M5 Max)

```sh
.venv/bin/python -u nanogpt/train.py configs/baseline.py              # -> results/baseline/
.venv/bin/python -u nanogpt/train.py configs/ablation_no_pos_emb.py   # -> results/ablation_no_pos_emb/
```

| Config | What it is |
|---|---|
| [`configs/baseline.py`](configs/baseline.py) | 6 layers / 6 heads / 384 dim, context 512, 13.77M params, 8,400 iters × 32,768 tokens = 275M tokens, seed 1337 |
| [`configs/ablation_no_pos_emb.py`](configs/ablation_no_pos_emb.py) | baseline with `use_pos_emb = False`, everything else the same |

- On CUDA, add `--device=cuda`. If the GPU doesn't support bf16 (e.g. a T4), also add `--dtype=float16`. Any config value can be overridden like this, e.g. `--max_iters=100` for a smoke test.
- Each run writes `ckpt.pt` (best val, gitignored), `eval_log.csv` (every 250 iters), and `train_log.csv` (every 10 iters).

## 3. Phase 1 figures and samples

```sh
.venv/bin/python scripts/plot_loss.py results/baseline                              # results/baseline/loss.png
.venv/bin/python scripts/plot_loss.py results/baseline results/ablation_no_pos_emb  # results/loss_compare.png
.venv/bin/python scripts/sample.py results/baseline results/ablation_no_pos_emb     # results/compare_*.md
.venv/bin/python scripts/structure_metrics.py results/baseline results/ablation_no_pos_emb  # results/structure_*.csv
```

Sampling is fixed (T=0.8, top-k 50, seed 1337, prompts in `scripts/prompts/`), so rerunning on the same checkpoint and device gives the same samples.

## 4. Phases 2–4

The commands are at the bottom of each phase doc. Short version:

```sh
.venv/bin/python scripts/phase2_build.py --no-generate && .venv/bin/python scripts/phase2_check.py
.venv/bin/python scripts/run_probes.py --out phase3/new_run
.venv/bin/python scripts/run_intervention.py --out phase4/new_run
.venv/bin/python -m unittest discover -s tests
```

## Fresh-clone check

On 2026-10-24 I cloned the repo into an empty folder and followed this README. `uv sync` installed from the lockfile, `data/prepare.py` rebuilt the same 22,065,336 / 1,288,571 tokens with byte-identical `tokenizer.json`, `train.bin`, `val.bin`, `meta.pkl`, and `sources.lock.json` (SHA-256), all 19 tests passed, and a 50-iter smoke run trained normally (loss 9.07 → 6.20).

## Layout

```
configs/                  baseline and ablation configs
data/                     prepare.py, sources.yaml, DATASHEET.md (raw/ and *.bin are generated)
docs/                     what I did in each phase, plus the AI-use log
nanogpt/                  vendored nanoGPT with [cs5090] patches
results/                  loss logs, curves, samples (checkpoints gitignored)
phase2/ phase3/ phase4/   inputs, outputs, evidence, findings, before/after
scripts/                  lm.py (load + generate), sampling, probes, intervention, analysis
tests/                    unit tests
```

## AI use

I used Claude Code and Codex on this project. The log is [`docs/ai-use-log.md`](docs/ai-use-log.md).

## Licenses

The vendored nanoGPT code is MIT ([`nanogpt/LICENSE`](nanogpt/LICENSE)). The training data isn't included in this repo. `data/prepare.py` re-clones each source under its own license (PSF-2.0, BSD-3-Clause, MIT, Apache-2.0).
