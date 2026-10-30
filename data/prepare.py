"""Build the Python training corpus from data/sources.yaml.

Steps: clone pinned sources -> select files -> filter -> exact dedup -> split by
file -> train byte-level BPE on the train split only -> write nanoGPT-format
train.bin / val.bin / meta.pkl, plus a per-file manifest and stats for the
data sheet.

Usage (from repo root):
    .venv/bin/python data/prepare.py            # full build
    .venv/bin/python data/prepare.py --skip-clone
"""

import argparse
import ast
import csv
import fnmatch
import hashlib
import json
import pickle
import subprocess
import sys
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import yaml
from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
OUT = ROOT / "processed"


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def clone(src):
    dest = RAW / src["name"]
    if not dest.exists():
        print(f"cloning {src['name']} @ {src['ref']}")
        git("clone", "--quiet", "--depth", "1", "--branch", src["ref"], src["url"], str(dest))
    return git("rev-parse", "HEAD", cwd=dest)


def glob_match(path, pattern):
    # fnmatch's '*' already crosses '/', so only a leading '**/' needs care
    # (it should also match files at the repo root).
    if fnmatch.fnmatchcase(path, pattern):
        return True
    return pattern.startswith("**/") and fnmatch.fnmatchcase(path, pattern[3:])


def select_files(src):
    base = RAW / src["name"]
    for p in sorted(base.rglob("*.py")):
        rel = p.relative_to(base).as_posix()
        if rel.startswith(".git/"):
            continue
        if any(glob_match(rel, pat) for pat in src["include"]) and not any(
            glob_match(rel, pat) for pat in src.get("exclude", [])
        ):
            yield rel, p


def normalize(raw_bytes):
    text = raw_bytes.decode("utf-8")  # raises on non-UTF-8 -> filtered
    return text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")


def filter_reason(text, nbytes, cfg):
    """Return None if the file is kept, else a short drop reason."""
    if nbytes > cfg["max_bytes"]:
        return "too_large"
    lines = text.split("\n")
    if sum(1 for ln in lines if ln.strip()) < cfg["min_nonblank_lines"]:
        return "too_short"
    if max((len(ln) for ln in lines), default=0) > cfg["max_line_chars"]:
        return "long_line"
    if cfg["require_ast_parse"]:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # e.g. invalid escape SyntaxWarnings
                ast.parse(text)
        except (SyntaxError, ValueError):
            return "ast_parse_failed"
    return None


def content_hash(text):
    # Exact dedup key: ignore trailing whitespace differences.
    norm = "\n".join(ln.rstrip() for ln in text.strip().split("\n"))
    return hashlib.sha256(norm.encode()).hexdigest()


def is_val(repo, rel, seed, frac):
    h = hashlib.sha256(f"{seed}:{repo}:{rel}".encode()).digest()
    return int.from_bytes(h[:8], "big") / 2**64 < frac


def train_tokenizer(texts, cfg):
    tok = Tokenizer(models.BPE())
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=cfg["vocab_size"],
        special_tokens=[cfg["eot_token"]],
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
        show_progress=True,
    )
    tok.train_from_iterator(texts, trainer=trainer, length=len(texts))
    return tok


def encode_split(tok, texts, eot_id):
    ids = []
    for enc in tok.encode_batch(texts):
        ids.extend(enc.ids)
        ids.append(eot_id)
    arr = np.array(ids, dtype=np.uint16)
    assert arr.max() < 2**16
    return arr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "sources.yaml"))
    ap.add_argument("--skip-clone", action="store_true", help="use existing data/raw checkouts")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config))
    RAW.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)

    lock = {}
    for src in cfg["sources"]:
        if args.skip_clone:
            lock[src["name"]] = git("rev-parse", "HEAD", cwd=RAW / src["name"])
        else:
            lock[src["name"]] = clone(src)

    # Held-out hashes first, so any identical file in a training repo is dropped.
    manifest = []
    heldout_hashes = set()
    candidates = []  # (src, rel, text, nbytes, hash)
    for src in cfg["sources"]:
        for rel, path in select_files(src):
            raw = path.read_bytes()
            row = {"repo": src["name"], "path": rel, "role": src["role"], "bytes": len(raw)}
            try:
                text = normalize(raw)
            except UnicodeDecodeError:
                manifest.append({**row, "status": "dropped", "reason": "not_utf8", "split": ""})
                continue
            reason = filter_reason(text, len(raw), cfg["filters"])
            if reason:
                manifest.append({**row, "status": "dropped", "reason": reason, "split": ""})
                continue
            h = content_hash(text)
            if src["role"] == "heldout":
                heldout_hashes.add(h)
                manifest.append({**row, "status": "kept", "reason": "", "split": "heldout"})
            else:
                candidates.append((src, rel, text, len(raw), h, row))

    seen = set()
    splits = defaultdict(list)
    for src, rel, text, nbytes, h, row in candidates:
        if h in heldout_hashes:
            manifest.append({**row, "status": "dropped", "reason": "dup_of_heldout", "split": ""})
            continue
        if h in seen:
            manifest.append({**row, "status": "dropped", "reason": "exact_dup", "split": ""})
            continue
        seen.add(h)
        split = "val" if is_val(src["name"], rel, cfg["split"]["seed"], cfg["split"]["val_fraction"]) else "train"
        splits[split].append(text)
        manifest.append({**row, "status": "kept", "reason": "", "split": split})

    print(f"files: train={len(splits['train'])} val={len(splits['val'])}")
    tok = train_tokenizer(splits["train"], cfg["tokenizer"])
    eot_id = tok.token_to_id(cfg["tokenizer"]["eot_token"])
    tok.save(str(OUT / "tokenizer.json"))

    stats = {"sources": lock, "splits": {}, "drops": {}, "by_repo": {}}
    for split in ("train", "val"):
        arr = encode_split(tok, splits[split], eot_id)
        arr.tofile(OUT / f"{split}.bin")
        stats["splits"][split] = {
            "files": len(splits[split]),
            "bytes": sum(len(t.encode()) for t in splits[split]),
            "tokens": int(arr.size),
        }
        print(f"{split}: {arr.size:,} tokens")

    with open(OUT / "meta.pkl", "wb") as f:
        pickle.dump({"vocab_size": tok.get_vocab_size(), "tokenizer": "tokenizer.json", "eot_id": eot_id}, f)

    stats["drops"] = dict(Counter(r["reason"] for r in manifest if r["status"] == "dropped"))
    by_repo = defaultdict(Counter)
    for r in manifest:
        by_repo[r["repo"]][r["split"] or f"dropped:{r['reason']}"] += 1
    stats["by_repo"] = {k: dict(v) for k, v in by_repo.items()}
    stats["vocab_size"] = tok.get_vocab_size()
    stats["python"] = sys.version.split()[0]

    json.dump(lock, open(OUT / "sources.lock.json", "w"), indent=2)
    json.dump(stats, open(OUT / "stats.json", "w"), indent=2)
    with open(OUT / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["repo", "path", "role", "bytes", "status", "reason", "split"])
        w.writeheader()
        w.writerows(manifest)
    print(json.dumps(stats["splits"], indent=2))
    print("drops:", stats["drops"])


if __name__ == "__main__":
    main()
