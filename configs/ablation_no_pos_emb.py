# Ablation: identical to the baseline except the learned position embedding is removed.
# Run from repo root:  .venv/bin/python nanogpt/train.py configs/ablation_no_pos_emb.py
exec(open('configs/baseline.py').read())

out_dir = 'results/ablation_no_pos_emb'
use_pos_emb = False
