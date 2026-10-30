"""Regression checks for retaining Phase 2 evidence and human judgments."""
import contextlib
import csv
import io
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import phase2_build as build


class CachedRunTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name) / "phase2"
        shutil.copytree(build.OUT, self.out)
        self.selection = [build.SELECTION[0]]
        results = self.out / "results.csv"
        rows = list(csv.DictReader(io.StringIO(results.read_text())))[:1]
        rows[0].update(decision="edit", note="test-only judgment", minutes_to_check="2")
        with results.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        self.old_row = rows[0]

    def run_build(self, *args):
        with patch.object(build, "OUT", self.out), patch.object(build, "SELECTION", self.selection), patch.object(sys, "argv", ["phase2_build", *args]), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            build.main()

    def test_cached_rebuild_preserves_metrics_judgments_and_raw(self):
        raw = {p.name: p.read_bytes() for p in (self.out / "outputs").glob("*.raw.txt")}
        self.run_build("--no-generate")
        row = next(csv.DictReader(io.StringIO((self.out / "results.csv").read_text())))
        self.assertEqual(row, self.old_row)
        self.assertEqual(raw, {p.name: p.read_bytes() for p in (self.out / "outputs").glob("*.raw.txt")})

    def test_generation_with_judgments_is_blocked(self):
        with patch.object(build, "LM") as lm, self.assertRaises(SystemExit):
            self.run_build()
        lm.assert_not_called()

    def test_changed_prompt_blocks_cached_rebuild_before_writes(self):
        prompt = next((self.out / "inputs").glob("01*.prompt.py"))
        prompt.write_text("different prompt")
        before = (self.out / "results.csv").read_bytes()
        with self.assertRaises(SystemExit):
            self.run_build("--no-generate")
        self.assertEqual(before, (self.out / "results.csv").read_bytes())

    def test_missing_raw_blocks_cached_rebuild_before_writes(self):
        next((self.out / "outputs").glob("01*.raw.txt")).unlink()
        before = (self.out / "results.csv").read_bytes()
        with self.assertRaises(SystemExit):
            self.run_build("--no-generate")
        self.assertEqual(before, (self.out / "results.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
