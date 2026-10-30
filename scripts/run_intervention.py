"""Phase 4 intervention: static-check candidate filter (software-system layer).

    .venv/bin/python scripts/run_intervention.py --out phase4/static_filter_k8

For each probe:
  1. Candidate 0 is generated with the probe's own decoding params (identical to the
     Phase 3 baseline, so unchanged probes reproduce the baseline exactly).
  2. If candidate 0 fails the static check, draw up to K-1 more candidates
     (T=0.8, top-k 50, seeds 1..K-1, same token cap) and return the first that passes.
  3. If none passes, fall back to candidate 0.

Static check (never executes generated code): the prompt + completion parses, the
function has a generated body, and no referenced global name is unresolved
(analyze_probes.static_evidence). It targets `syntax` and `invented-api` failures.

The model, checkpoint, probes, prompt format and token cap are unchanged. Runs on CPU /
float32 to match phase3/baseline. Output records use the run_probes.py schema plus
`candidates` and `selected_index`, so analyze_probes.py and check_probe_behavior.py work as-is.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import time

import torch

from analyze_probes import static_evidence
from lm import LM, ROOT
from run_probes import cut_body, load_probes, sha256

RETRY_DECODING = {"temperature": 0.8, "top_k": 50}


def passes_static_check(prompt, completion):
    ev = static_evidence(prompt, completion)
    return ev["parses"] and ev["has_generated_body"] and not ev["unresolved_globals"], ev


def generate_filtered(lm, probe, k):
    """Return (selected_index, candidates). Each candidate records its decoding and check result."""
    base = probe["decoding_params"]
    schedule = [dict(base)] + [dict(base, **RETRY_DECODING, seed=s) for s in range(1, k)]
    candidates = []
    for i, params in enumerate(schedule):
        started = time.monotonic()
        raw = lm.complete(probe["prompt"], **params)
        completion = cut_body(raw)
        ok, ev = passes_static_check(probe["prompt"], completion)
        candidates.append(dict(index=i, decoding_params=params, raw=raw, completion=completion,
                               passed=ok, parses=ev["parses"], unresolved_globals=ev["unresolved_globals"],
                               elapsed_seconds=round(time.monotonic() - started, 3)))
        if ok:
            return i, candidates
    return 0, candidates


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", type=Path, default=ROOT / "phase3/probes.jsonl")
    ap.add_argument("--ckpt", type=Path, default=ROOT / "results/baseline/ckpt.pt")
    ap.add_argument("--out", type=Path, default=ROOT / "phase4/static_filter_k8")
    ap.add_argument("--k", type=int, default=8, help="max candidates per probe, including candidate 0")
    args = ap.parse_args()

    probes = load_probes(args.probes)
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        ap.error("Output directory is not empty; use a fresh directory")
    lm = LM(args.ckpt, device="cpu")  # match phase3/baseline (cpu, float32)
    provenance = dict(checkpoint_sha256=sha256(args.ckpt), probes_sha256=sha256(args.probes),
                      tokenizer_sha256=sha256(ROOT / "data/processed/tokenizer.json"),
                      runner_sha256=sha256(__file__), lm_sha256=sha256(ROOT / "scripts/lm.py"),
                      model_sha256=sha256(ROOT / "nanogpt/model.py"),
                      dependency_lock_sha256=sha256(ROOT / "uv.lock"),
                      python=platform.python_version(), torch=torch.__version__, device=lm.device,
                      model_dtype=str(next(lm.model.parameters()).dtype), block_size=lm.block_size,
                      checkpoint_iter=lm.iter_num, checkpoint_val_loss=lm.best_val_loss,
                      intervention=dict(name="static_check_filter", k=args.k, retry_decoding=RETRY_DECODING,
                                        check="parses and has body and no unresolved globals"))
    manifest = dict(started_at=datetime.now(timezone.utc).isoformat(), provenance=provenance,
                    checkpoint=str(args.ckpt.relative_to(ROOT)),
                    git_head=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                    git_dirty=bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)),
                    completed=0)
    (args.out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")

    total_candidates = 0
    for i, p in enumerate(probes, 1):
        started = time.monotonic()
        selected, candidates = generate_filtered(lm, p, args.k)
        total_candidates += len(candidates)
        chosen = candidates[selected]
        record = dict(probe=p, raw=chosen["raw"], completion=chosen["completion"],
                      elapsed_seconds=round(time.monotonic() - started, 3), provenance=provenance,
                      selected_index=selected, any_passed=any(c["passed"] for c in candidates),
                      candidates=candidates)
        (args.out / f"{p['probe_id']}.json").write_text(json.dumps(record, indent=2) + "\n")
        print(f"[{i}/{len(probes)}] {p['probe_id']}: {len(candidates)} candidate(s), selected #{selected}"
              f"{'' if record['any_passed'] else ' (fallback: none passed)'}", flush=True)
    manifest.update(completed=len(probes), total_candidates=total_candidates,
                    completed_at=datetime.now(timezone.utc).isoformat())
    (args.out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
