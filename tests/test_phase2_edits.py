"""Check the three proposed small edits independently of untouched generations."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data/raw/httpx"))
from httpx import codes


def edited(fid, signature):
    body = (ROOT / "phase2/edits" / f"{fid}.completion.py").read_text()
    namespace = {"codes": codes}
    exec(f"def candidate({signature}):\n" + body, namespace)
    return namespace["candidate"]


class ProposedEditTests(unittest.TestCase):
    def test_status_boundaries(self):
        fn = edited("01_Response_is_success", "self")
        for status in (199, 200, 204, 299, 300, 404):
            with self.subTest(status=status):
                self.assertEqual(fn(SimpleNamespace(status_code=status)), 200 <= status < 300)

    def test_header_types_and_encoding(self):
        fn = edited("03__normalize_header_value", 'value, encoding=None')
        self.assertEqual(fn("abc"), b"abc")
        self.assertEqual(fn(b"abc"), b"abc")
        self.assertEqual(fn("é", "utf-8"), b"\xc3\xa9")
        with self.assertRaises(TypeError):
            fn(42)
        with self.assertRaises(UnicodeEncodeError):
            fn("é")

    def test_primitive_special_cases_and_fallback(self):
        fn = edited("09_primitive_value_to_str", "value")
        for value, expected in [(True, "true"), (False, "false"), (None, ""), (42, "42"), ("abc", "abc")]:
            with self.subTest(value=value):
                self.assertEqual(fn(value), expected)


if __name__ == "__main__":
    unittest.main()
