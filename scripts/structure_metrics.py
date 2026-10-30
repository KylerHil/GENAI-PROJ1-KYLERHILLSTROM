"""Structural quality of generations: indentation, bracket balance, parseability, repetition.

    .venv/bin/python scripts/structure_metrics.py results/baseline results/ablation_no_pos_emb

Samples every prompt in scripts/prompts/phase1_samples.jsonl with N seeds per model and writes
results/structure_<a>_vs_<b>.csv (one row per sample) plus a printed summary.
"""

import argparse
import ast
import csv
import json
import warnings
from pathlib import Path

from lm import LM, ROOT

PAIRS = {")": "(", "]": "[", "}": "{"}


def bracket_errors(code):
    """Count closers that don't match the innermost opener, ignoring strings/comments."""
    stack, errors, i, n = [], 0, 0, len(code)
    while i < n:
        c = code[i]
        if c == "#":
            while i < n and code[i] != "\n":
                i += 1
            continue
        if c in "'\"":
            q = code[i:i + 3] if code[i:i + 3] in ('"""', "'''") else c
            j = code.find(q, i + len(q))
            if len(q) == 1:  # single-quoted strings end at the line
                nl = code.find("\n", i + 1)
                if j == -1 or (nl != -1 and nl < j):
                    j = nl if nl != -1 else n
            i = (j + len(q)) if j != -1 else n
            continue
        if c in "([{":
            stack.append(c)
        elif c in PAIRS:
            if stack and stack[-1] == PAIRS[c]:
                stack.pop()
            else:
                errors += 1
        i += 1
    return errors


def parses_after_trim(code, max_trim=8):
    """Generation is cut at max_new_tokens, so drop up to max_trim trailing lines before parsing."""
    lines = code.rstrip("\n").split("\n")
    for k in range(0, min(max_trim, len(lines) - 1) + 1):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ast.parse("\n".join(lines[: len(lines) - k]))
            return True
        except (SyntaxError, ValueError):
            continue
    return False


def indent_ok_fraction(completion):
    lines = [ln for ln in completion.split("\n") if ln.strip()]
    if not lines:
        return 1.0
    ok = sum(1 for ln in lines if "\t" not in ln[: len(ln) - len(ln.lstrip())]
             and (len(ln) - len(ln.lstrip(" "))) % 4 == 0)
    return ok / len(lines)


def repeated_line_fraction(completion):
    lines = [ln.strip() for ln in completion.split("\n") if ln.strip()]
    return 1 - len(set(lines)) / len(lines) if lines else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--max-new-tokens", type=int, default=160)
    ap.add_argument("--prompts", default=str(ROOT / "scripts" / "prompts" / "phase1_samples.jsonl"))
    args = ap.parse_args()

    prompts = [json.loads(line) for line in open(args.prompts) if line.strip()]
    rows = []
    for run in args.runs:
        lm = LM(Path(run) / "ckpt.pt")
        name = Path(run).name
        for p in prompts:
            for seed in range(args.seeds):
                out = lm.complete(p["prompt"], args.max_new_tokens, 0.8, 50, seed)
                full = p["prompt"] + out
                rows.append({
                    "run": name, "prompt": p["id"], "seed": seed,
                    "parses": int(parses_after_trim(full)),
                    "bracket_errors": bracket_errors(full),
                    "indent_ok": round(indent_ok_fraction(out), 4),
                    "repeated_lines": round(repeated_line_fraction(out), 4),
                })

    out = ROOT / "results" / f"structure_{'_vs_'.join(Path(r).name for r in args.runs)}.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print(f"{'run':<22}{'n':>5}{'parses':>9}{'bracket-err samples':>21}{'mean bracket errs':>19}{'indent ok':>11}{'repeated lines':>16}")
    for run in dict.fromkeys(r["run"] for r in rows):
        rs = [r for r in rows if r["run"] == run]
        n = len(rs)
        print(f"{run:<22}{n:>5}{sum(r['parses'] for r in rs) / n:>9.1%}"
              f"{sum(r['bracket_errors'] > 0 for r in rs) / n:>21.1%}"
              f"{sum(r['bracket_errors'] for r in rs) / n:>19.2f}"
              f"{sum(r['indent_ok'] for r in rs) / n:>11.1%}"
              f"{sum(r['repeated_lines'] for r in rs) / n:>16.1%}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
