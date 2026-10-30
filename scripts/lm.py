"""Load a trained checkpoint + tokenizer and generate completions.

Shared by sample.py and the Phase 2/3/4 scripts so every phase decodes the same way.
"""

import os
import pickle
import sys
from pathlib import Path

import torch
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "nanogpt"))
from model import GPT, GPTConfig  # noqa: E402


def default_device():
    return "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")


class LM:
    def __init__(self, ckpt_path, data_dir=ROOT / "data" / "processed", device=None):
        self.device = device or default_device()
        ckpt = torch.load(ckpt_path, map_location=self.device)
        model = GPT(GPTConfig(**ckpt["model_args"]))
        state = {k.removeprefix("_orig_mod."): v for k, v in ckpt["model"].items()}
        model.load_state_dict(state)
        self.model = model.to(self.device).eval()
        self.iter_num = ckpt.get("iter_num")
        self.best_val_loss = float(ckpt.get("best_val_loss", float("nan")))
        self.block_size = model.config.block_size
        meta = pickle.load(open(os.path.join(data_dir, "meta.pkl"), "rb"))
        self.tok = Tokenizer.from_file(os.path.join(data_dir, meta["tokenizer"]))
        self.eot_id = meta["eot_id"]

    @torch.no_grad()
    def complete(self, prompt, max_new_tokens=200, temperature=0.8, top_k=50, seed=1337):
        """Return only the generated continuation (prompt excluded).

        temperature=0 means greedy decoding. Generation stops at <|endoftext|>.
        """
        g = torch.Generator(device="cpu").manual_seed(seed)
        ids = self.tok.encode(prompt).ids
        idx = torch.tensor([ids], dtype=torch.long, device=self.device)
        out = []
        for _ in range(max_new_tokens):
            logits, _ = self.model(idx[:, -self.block_size:])
            logits = logits[0, -1, :].float()
            if temperature == 0:
                nxt = int(torch.argmax(logits))
            else:
                logits = logits / temperature
                if top_k:
                    v, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                    logits[logits < v[-1]] = -float("inf")
                probs = torch.softmax(logits, dim=-1).cpu()
                nxt = int(torch.multinomial(probs, 1, generator=g))
            if nxt == self.eot_id:
                break
            out.append(nxt)
            idx = torch.cat([idx, torch.tensor([[nxt]], device=self.device)], dim=1)
        return self.tok.decode(out)
