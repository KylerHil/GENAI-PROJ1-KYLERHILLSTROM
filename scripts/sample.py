"""Generate from fixed prompts so runs can be compared side by side.

    .venv/bin/python scripts/sample.py results/baseline
    .venv/bin/python scripts/sample.py results/baseline results/ablation_x   # side-by-side

Writes <run_dir>/samples.md (or results/compare_<a>_vs_<b>.md for two runs).
"""

import argparse
import json
from pathlib import Path

from lm import LM, ROOT

PROMPTS = ROOT / "scripts" / "prompts" / "phase1_samples.jsonl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help="run dirs containing ckpt.pt")
    ap.add_argument("--prompts", default=str(PROMPTS))
    ap.add_argument("--max-new-tokens", type=int, default=160)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--top-k", type=int, default=50)
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()

    prompts = [json.loads(line) for line in open(args.prompts) if line.strip()]
    models = {Path(r).name: LM(Path(r) / "ckpt.pt") for r in args.runs}
    params = f"temperature={args.temperature}, top_k={args.top_k}, max_new_tokens={args.max_new_tokens}, seed={args.seed}"

    lines = [f"# Samples: {' vs '.join(models)}", "", f"Decoding: {params}", ""]
    for name, lm in models.items():
        lines.append(f"- `{name}`: iter {lm.iter_num}, best val loss {lm.best_val_loss:.4f}")
    for p in prompts:
        lines += ["", f"## {p['id']}", "", "Prompt:", "```python", p["prompt"].rstrip("\n"), "```"]
        for name, lm in models.items():
            text = lm.complete(p["prompt"], args.max_new_tokens, args.temperature, args.top_k, args.seed)
            lines += ["", f"**{name}**", "```python", p["prompt"] + text, "```"]

    if len(args.runs) == 1:
        out = Path(args.runs[0]) / "samples.md"
    else:
        out = ROOT / "results" / f"compare_{'_vs_'.join(models)}.md"
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
