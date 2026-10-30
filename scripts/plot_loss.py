"""Plot train/val loss curves from one or more runs' eval_log.csv.

    .venv/bin/python scripts/plot_loss.py results/baseline [results/ablation_x ...]

Writes loss.png into the single run dir, or results/loss_compare.png for several.
"""

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def read(run):
    rows = list(csv.DictReader(open(Path(run) / "eval_log.csv")))
    tok = [int(r["tokens"]) / 1e6 for r in rows]
    return tok, [float(r["train_loss"]) for r in rows], [float(r["val_loss"]) for r in rows]


def main():
    runs = sys.argv[1:]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for i, run in enumerate(runs):
        tok, tr, va = read(run)
        color = f"C{i}"
        name = Path(run).name
        ax.plot(tok, tr, color=color, linestyle="--", alpha=0.7, label=f"{name} train")
        ax.plot(tok, va, color=color, label=f"{name} val")
        best = min(range(len(va)), key=va.__getitem__)
        ax.annotate(f"{va[best]:.3f}", (tok[best], va[best]), textcoords="offset points", xytext=(0, -12),
                    ha="center", fontsize=8, color=color)
    ax.set_xlabel("training tokens (M)")
    ax.set_ylabel("cross-entropy loss (nats/token)")
    ax.set_ylim(top=min(ax.get_ylim()[1], 6))
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    out = Path(runs[0]) / "loss.png" if len(runs) == 1 else Path("results") / "loss_compare.png"
    fig.savefig(out, dpi=150)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
