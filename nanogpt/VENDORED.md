# Vendored nanoGPT

These files were copied from [karpathy/nanoGPT](https://github.com/karpathy/nanoGPT) at commit
`3adf61e154c3fe3fca428ad6bc3818b27a3b8291` (2025-11-12). The license is MIT (see `LICENSE`).

Files: `model.py`, `train.py`, `configurator.py`, `LICENSE`. Upstream `sample.py` is left out; use `scripts/sample.py`, which understands our BPE tokenizer.

## Local changes

Every change is marked with `[cs5090]` in the source. Run `grep -n cs5090 nanogpt/*.py` to list them.

| File | Change | Why |
|---|---|---|
| `train.py` | `data_dir` and `seed` config keys | data lives in `data/processed/`; seeds recorded per run |
| `train.py` | load `configurator.py` relative to the script | so it runs from the repo root |
| `train.py` | `device_type = 'mps'` for Apple GPUs; no autocast when `dtype='float32'` | upstream treats MPS as CPU, so bf16 autocast never turns on |
| `train.py` | `torch.amp.GradScaler(device_type, ...)` | replaces the deprecated CUDA-only API |
| `train.py` | write `eval_log.csv` (each eval) and `train_log.csv` (each log step) to `out_dir` | loss curves and reproducibility |
| `model.py` | `GPTConfig.use_pos_emb` (default `True`); when `False`, `wpe` isn't created or added | Phase 1 ablation |
| `train.py` | `use_pos_emb` config key, passed through `model_args` and kept on resume | Phase 1 ablation |
