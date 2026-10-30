"""Generate a reproducible Phase 3/4 run. Never execute generated code.

.venv/bin/python scripts/run_probes.py --out phase3/baseline
Use --resume only with the identical model, probes, environment, and runner.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import time

from lm import LM, ROOT
import torch


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cut_body(raw):
    """Keep a top-level function body; retain malformed interior lines for analysis."""
    kept = []
    for line in raw.split("\n"):
        if kept and line.strip() and len(line) == len(line.lstrip()):
            break
        kept.append(line)
    return "\n".join(kept).rstrip()


def load_probes(path):
    probes = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    ids = [p["probe_id"] for p in probes]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate probe IDs")
    for p in probes:
        if not p["probe_id"].replace("_", "").isalnum():
            raise ValueError("Probe IDs must be alphanumeric with underscores")
        if not p["prompt"] or p["prompt"].endswith("\n"):
            raise ValueError("Expected nonempty prompt without trailing newline")
    return probes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", type=Path, default=ROOT / "phase3/probes.jsonl")
    ap.add_argument("--ckpt", type=Path, default=ROOT / "results/baseline/ckpt.pt")
    ap.add_argument("--out", type=Path, default=ROOT / "phase3/baseline")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()
    probes = load_probes(args.probes)
    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / "run.json"
    if any(args.out.iterdir()) and not args.resume:
        ap.error("Output directory is not empty; use a fresh directory or --resume")
    if args.resume and not manifest_path.exists():
        ap.error("Cannot resume without run.json")
    lm = LM(args.ckpt)
    for p in probes:
        count = len(lm.tok.encode(p["prompt"]).ids)
        if count != p["prompt_tokens"] or count + p["decoding_params"]["max_new_tokens"] > lm.block_size:
            ap.error(f"Token count/context mismatch for {p['probe_id']}")
    provenance = dict(checkpoint_sha256=sha256(args.ckpt), probes_sha256=sha256(args.probes),
                      tokenizer_sha256=sha256(ROOT / "data/processed/tokenizer.json"),
                      runner_sha256=sha256(__file__), lm_sha256=sha256(ROOT / "scripts/lm.py"),
                      model_sha256=sha256(ROOT / "nanogpt/model.py"),
                      dependency_lock_sha256=sha256(ROOT / "uv.lock"),
                      python=platform.python_version(), torch=torch.__version__, device=lm.device,
                      model_dtype=str(next(lm.model.parameters()).dtype), block_size=lm.block_size,
                      checkpoint_iter=lm.iter_num, checkpoint_val_loss=lm.best_val_loss)
    if args.resume:
        manifest = json.loads(manifest_path.read_text())
        if manifest["provenance"] != provenance:
            ap.error("Resume provenance mismatch; use a new output directory")
    else:
        manifest = dict(started_at=datetime.now(timezone.utc).isoformat(), provenance=provenance,
                        checkpoint=str(args.ckpt.relative_to(ROOT)) if args.ckpt.is_relative_to(ROOT) else str(args.ckpt),
                        git_head=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                        git_dirty=bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)),
                        completed=0)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    for i, p in enumerate(probes, 1):
        path = args.out / f"{p['probe_id']}.json"
        if path.exists():
            cached = json.loads(path.read_text())
            if cached["probe"] != p or cached["provenance"] != provenance:
                ap.error(f"Cached result mismatch: {path}")
            print(f"[{i}/{len(probes)}] cached {p['probe_id']}", flush=True)
            continue
        started = time.monotonic()
        raw = lm.complete(p["prompt"], **p["decoding_params"])
        record = dict(probe=p, raw=raw, completion=cut_body(raw),
                      elapsed_seconds=round(time.monotonic()-started, 3), provenance=provenance)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(record, indent=2) + "\n")
        temp.replace(path)
        print(f"[{i}/{len(probes)}] {p['probe_id']}: {record['elapsed_seconds']}s", flush=True)
    manifest.update(completed=len(probes), completed_at=datetime.now(timezone.utc).isoformat())
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
