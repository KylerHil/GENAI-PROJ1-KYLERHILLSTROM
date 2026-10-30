# Baseline: 6L/6H/384d, context 512, byte-level BPE 8192 (see docs/phase1-build.md).
# Run from repo root:  .venv/bin/python nanogpt/train.py configs/baseline.py

out_dir = 'results/baseline'
data_dir = 'data/processed'
seed = 1337

# model
n_layer = 6
n_head = 6
n_embd = 384
block_size = 512
dropout = 0.1  # small corpus seen for several epochs -> some regularisation
bias = False

# batch: 32 x 2 x 512 = 32,768 tokens / iter
batch_size = 32
gradient_accumulation_steps = 2

# optimiser / schedule (max_iters set from the token budget; see docs)
learning_rate = 1e-3
max_iters = 8400  # 8400 x 32,768 = 275M tokens = 20 x 13.77M params (~12.5 epochs)
lr_decay_iters = 8400
min_lr = 1e-4
warmup_iters = 200
weight_decay = 0.1
beta1 = 0.9
beta2 = 0.95
grad_clip = 1.0

# eval / logging
eval_interval = 250
eval_iters = 100
log_interval = 10
always_save_checkpoint = False  # keep the best-val checkpoint

# system
device = 'mps'
dtype = 'bfloat16'
compile = False
