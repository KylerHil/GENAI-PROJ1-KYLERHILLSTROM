# Phase 1: Build & Understand

## Setup

- nanoGPT vendored at `3adf61e` in `nanogpt/`. My patches (MPS autocast, CSV loss logs, a switch to turn off position embeddings) are listed in `nanogpt/VENDORED.md`.
- Python 3.12, torch 2.14.0, tokenizers 0.23.2, numpy 2.5.3, pinned in `pyproject.toml` and `uv.lock`.
- Trained locally on an M5 Max with MPS and bf16. bf16 ran at about 340 ms/iter vs 480 ms/iter for fp32, so I went with bf16. Upstream nanoGPT treats `mps` like CPU and skips autocast, so I had to patch that.
- The best-val checkpoint is saved every 250 iters.

## Data

Full details are in the [data sheet](../data/DATASHEET.md). Short version:

- 14 permissive repos (CPython, Django, SQLAlchemy, Pydantic, FastAPI, Pallets, etc.) pinned in `data/sources.yaml`. httpx is held out completely for Phases 2 and 3.
- Filter: `.py` only, UTF-8, at least 5 non-blank lines, no line over 1,000 chars, must pass `ast.parse`.
- Exact dedup only (29 files dropped). I didn't do near-dup dedup.
- Split by file, 95/5 per repo, from a deterministic hash: 5,751 train / 321 val files.
- Byte-level BPE, vocab 8,192, trained on the train split only. 22,065,336 train / 1,288,571 val tokens.

My first corpus was only 7.4M tokens, which would have meant about 37 epochs to hit 20× params. I added CPython's tests, SQLAlchemy, aiohttp, urllib3, Starlette, FastAPI, Pydantic, and Rich to get to 22.1M (about 12.5 epochs). That's still a lot of repetition, so I kept the best-val checkpoint and watched for overfitting.

## Baseline

| Setting | Value |
|---|---|
| Layers / heads / embd | 6 / 6 / 384 |
| Context | 512 |
| Params | 13.77M (nanoGPT's count, which leaves out position embeddings) |
| Training tokens | 275M = 20 × params = 8,400 iters × 32,768 tokens, about 12.5 epochs |
| Precision | bf16 autocast on MPS |
| Other | dropout 0.1, AdamW, lr 1e-3 → 1e-4 cosine, warmup 200, wd 0.1, seed 1337. Everything is in [`configs/baseline.py`](../configs/baseline.py) |

### Results

| Metric | Value |
|---|---|
| Wall-clock | about 52 min |
| Best val loss | **1.4907** at iter 8000 (the saved checkpoint) |
| Final eval (iter 8250) | train 1.2539 / val 1.4927 |
| Train/val gap | +0.05 at 1.5 epochs, +0.18 at 7, +0.23 at 12 |

Loss curve: [`results/baseline/loss.png`](../results/baseline/loss.png).

- Step 0 loss was 9.07, about ln(8192) = 9.01, which is what random guessing over the vocab should give.
- Val loss kept going down slowly the whole run. The gap kept growing, so there's some overfitting, but val never turned back up.
- The samples ([`results/baseline/samples.md`](../results/baseline/samples.md)) look like Python: right indentation, believable names and docstrings. The logic is wrong though, e.g. `return n-th Fibonacci(...)`. It leaves parens unbalanced, uses `json` without importing it, gets stuck repeating lines, and often starts the same `def` over again.

### Trailing newline problem

If the prompt ends with `\n`, the model almost never writes the function body. On the fibonacci prompt with seeds 0–9 it wrote a body 0/10 times with the newline and 10/10 times without it. The tokenizer merges a newline with the indentation after it into one token (`ĊĠĠĠ`), so a lone `Ċ` in the training data is almost always followed by an unindented line, and the model goes back to column 0. The original samples are in `results/baseline/samples_trailing_newline.md`. After this I stopped ending prompts with a newline. `scripts/lm.py` doesn't fix it automatically, so Phases 2 and 3 see the model's raw behavior.

## Ablation: no position embeddings

**Change:** [`configs/ablation_no_pos_emb.py`](../configs/ablation_no_pos_emb.py) is the baseline plus `use_pos_emb = False`. That removes the `wpe` table (512 × 384 = 196,608 params), so the input is only the token embedding and the causal mask is the only source of order information. Data, seed, token budget, and schedule are the same as the baseline.

> **Prediction (written 2026-09-28, before the ablation run started; baseline was mid-training at ~iter 4000, val ≈ 1.64):**
>
> Ablation: Take out the learned position embeddings and keep everything else the same: data, seed, token budget, and the 6/6/384 setup.
>
> Validation loss: I think the final val loss ends up around 1.9, compared to around 1.7 for the baseline. So about 0.1–0.3 worse, not a total failure.
>
> Why: The causal mask still gives the model some sense of order, since every token sees a different set of tokens before it. But nothing tells it which position a token is in or how far apart two tokens are. I think it'll still learn some ordering on its own, just not as well as when it's given position embeddings.
>
> Generated code: I think it'll still look like code, with real keywords and short expressions. Compared to the baseline I expect messier indentation, more missing or misplaced closing brackets and parens, and more trouble staying inside the right function or block over longer outputs. Short, common patterns will probably still look pretty convincing.
>
> Training: I expect it to converge slower and end with a somewhat higher loss, but not to blow up. Taking away position embeddings makes the task harder, but I don't see why it would make training numerically unstable.

### Results

Curves: [`results/loss_compare.png`](../results/loss_compare.png). Side-by-side samples: [`results/compare_baseline_vs_ablation_no_pos_emb.md`](../results/compare_baseline_vs_ablation_no_pos_emb.md). Structure metrics: [`results/structure_baseline_vs_ablation_no_pos_emb.csv`](../results/structure_baseline_vs_ablation_no_pos_emb.csv).

| | Baseline | No pos emb | Δ |
|---|---|---|---|
| Best val loss | 1.4907 (iter 8000) | 1.5451 (iter 7750) | **+0.054** |
| Final eval val (iter 8250) | 1.4927 | 1.5610 | +0.068 |
| Final eval train | 1.2539 | 1.3180 | +0.064 |
| Params | 13.96M total | 13.77M total | −196,608 |
| Wall-clock to iter 8250 | 51.4 min | 51.7 min | about the same |

Val loss gap at the same iteration (ablation − baseline):

| Iter | 250 | 500 | 750 | 1000 | 1250 | 1500 | 2000 | 3000 | 4000 | 5000 | 6000 | 7000 | 8000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Δ val | +0.15 | +0.22 | **+0.35** | +0.30 | +0.18 | +0.15 | +0.17 | +0.12 | +0.08 | +0.06 | +0.07 | +0.04 | +0.06 |

Structure of the generated code, 6 prompts × 20 seeds = 120 samples per model (T=0.8, top-k 50, 160 new tokens):

| Metric | Baseline | No pos emb |
|---|---|---|
| Parses (after trimming up to 8 cut-off lines at the end) | 88.3% | 87.5% |
| Samples with a mismatched closing bracket | 3/120 | 5/120 |
| Mean mismatched brackets per sample | 0.03 | 0.07 |
| Lines indented to a multiple of 4 | 99.9% | 99.8% |
| Repeated lines | 31.0% | 32.6% |

With 120 samples, a difference like 3 vs 5 bracket errors is just noise.

### Prediction vs result

- **Val loss:** I was wrong about how big the effect would be. I said 0.1–0.3 worse, and the best val loss was only 0.054 worse.
- **Convergence:** this part was right. The gap peaked at +0.35 around iter 750 and then mostly closed.
- **Stability:** also right. Nothing blew up, and the wall-clock time was the same.
- **Generated code:** mostly wrong. I expected more indentation and bracket mistakes, but the numbers are basically the same as the baseline.

I think I underestimated how much order the model can figure out without position embeddings. The causal mask gives every token a different view of what came before it, and the tokenizer bakes indentation into the newline tokens, so a lot of the structure in code is already in the tokens themselves. I can't tell from this run which of those mattered more. It's also one seed per model and short samples, so a task that depends on distance could show a bigger gap. What I can say is that removing position embeddings hurt val loss a little, and the code structure changed less than I thought it would.
