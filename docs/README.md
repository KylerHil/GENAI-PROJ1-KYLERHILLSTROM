# Project 1 docs

CS 5090 Project 1: train a small Python code model from scratch with nanoGPT, use it on a real SE task, break it with probes, and make one fix based on what broke. Due Fri Oct 30, 2026.

| Doc | What's in it |
|---|---|
| [phase1-build.md](phase1-build.md) | Data, baseline, ablation (no position embeddings) |
| [phase2-use.md](phase2-use.md) | Function-body completion on 20 httpx functions |
| [phase3-evaluate.md](phase3-evaluate.md) | 28 probes, 24 findings, root causes, testability |
| [phase4-improve.md](phase4-improve.md) | Static-check candidate filter, before/after |
| [ai-use-log.md](ai-use-log.md) | AI-use log |

## Status

| Phase | Done | Result |
|---|---|---|
| 1. Build | Sep 28 | baseline val 1.4907, ablation 1.5451 (+0.054) |
| 2. Use | Sep 30 | 0 accept / 3 edit / 17 reject |
| 3. Evaluate | Oct 24 | 24 findings across 5 categories |
| 4. Improve | Oct 24 | static failures 7 → 0, but 0/7 replacements work |
| Report | in progress | submitted separately, with the handwritten reflection |

## Decisions

| # | Decision | What I picked |
|---|---|---|
| D1 | Compute | Local M5 Max, MPS + bf16. About 96k tok/s, around 50 min per run |
| D2 | Corpus | 14 permissive repos, 22.1M train tokens, httpx held out ([data sheet](../data/DATASHEET.md)) |
| D3 | Ablation | No position embeddings (`configs/ablation_no_pos_emb.py`) |
| D4 | SE task | Function-body completion on 20 held-out httpx functions |
| D5 | Phase 4 | Static-check candidate filter, K=8. Hypothesis written Oct 24, before the run |
