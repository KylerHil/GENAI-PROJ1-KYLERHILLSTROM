"""Selection logic of the Phase 4 static-check filter, using a scripted fake model."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run_intervention import generate_filtered, passes_static_check

PROBE = {"prompt": 'def f(x):\n    """doc"""', "decoding_params": {"max_new_tokens": 50, "temperature": 0.2, "top_k": 50, "seed": 1337}}


class FakeLM:
    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), []

    def complete(self, prompt, **params):
        self.calls.append(params)
        return self.outputs[len(self.calls) - 1]


class FilterTests(unittest.TestCase):
    def test_static_check(self):
        self.assertTrue(passes_static_check(PROBE["prompt"], "\n    return x + 1")[0])
        self.assertFalse(passes_static_check(PROBE["prompt"], "\n    return helper(x)")[0])  # unresolved global
        self.assertFalse(passes_static_check(PROBE["prompt"], "\n    return {x: x,")[0])     # does not parse
        self.assertFalse(passes_static_check(PROBE["prompt"], "")[0])                         # no body

    def test_passing_first_candidate_uses_baseline_decoding_only(self):
        lm = FakeLM(["\n    return x"])
        selected, cands = generate_filtered(lm, PROBE, k=8)
        self.assertEqual((selected, len(cands)), (0, 1))
        self.assertEqual(lm.calls[0], PROBE["decoding_params"])

    def test_retries_until_first_pass(self):
        lm = FakeLM(["\n    return helper(x)", "\n    return {x:", "\n    return -x", "\n    return x"])
        selected, cands = generate_filtered(lm, PROBE, k=8)
        self.assertEqual((selected, len(cands)), (2, 3))
        self.assertEqual(lm.calls[1]["temperature"], 0.8)
        self.assertEqual([c["seed"] for c in lm.calls], [1337, 1, 2])

    def test_fallback_to_candidate_zero_when_none_pass(self):
        lm = FakeLM(["\n    return helper(x)"] * 3)
        selected, cands = generate_filtered(lm, PROBE, k=3)
        self.assertEqual((selected, len(cands)), (0, 3))
        self.assertFalse(any(c["passed"] for c in cands))


if __name__ == "__main__":
    unittest.main()
