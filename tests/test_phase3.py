"""Regression checks for probe integrity, static evidence, and train-only overlap."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from analyze_probes import static_evidence, training_overlap
from run_probes import cut_body, load_probes
from check_probe_behavior import worker

ROOT = Path(__file__).resolve().parents[1]


class ProbeTests(unittest.TestCase):
    def test_fixed_set_and_paraphrase_controls(self):
        probes = load_probes(ROOT / "phase3/probes.jsonl")
        self.assertEqual(len(probes), 28)
        for p in probes:
            self.assertLessEqual(p["prompt_tokens"] + p["decoding_params"]["max_new_tokens"], 512)
            if p["group"] == "long_context":
                self.assertGreater(p["rule_to_cursor_tokens"], 256)
        for name in ("stringify", "unique", "safe_divide"):
            pair = [p for p in probes if p.get("pair_id") == name]
            self.assertEqual(len(pair), 2)
            self.assertEqual(pair[0]["decoding_params"], pair[1]["decoding_params"])
            self.assertEqual(pair[0]["examples"], pair[1]["examples"])
            self.assertNotEqual(pair[0]["prompt"], pair[1]["prompt"])

    def test_cut_does_not_repair_broken_body(self):
        self.assertEqual(cut_body('\n    if x:\n        return 1\n    if'), '\n    if x:\n        return 1\n    if')
        self.assertEqual(cut_body('\n    return 1\n\ndef other():\n    pass'), '\n    return 1')

    def test_empty_body_is_not_a_pass(self):
        result = static_evidence('def f():\n    """doc"""', '')
        self.assertTrue(result['parses'])
        self.assertFalse(result['has_generated_body'])

    def test_parse_and_global_flags(self):
        result = static_evidence('def f(x):\n    """doc"""', '\n    return missing(x)')
        self.assertEqual(result['unresolved_globals'], ['missing'])
        self.assertFalse(static_evidence('def f():\n    """doc"""', '\n    if')['parses'])

    def test_overlap_excludes_validation_heldout_and_prompt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'repo').mkdir()
            rows=[]
            for name, split, content in [('a.py','train','alpha beta gamma delta'), ('b.py','val','validation only words'), ('c.py','heldout','held out words')]:
                (root / 'repo' / name).write_text(content)
                rows.append(dict(repo='repo', path=name, status='kept', split=split))
            manifest=root / 'manifest.csv'
            with manifest.open('w', newline='') as f:
                writer=csv.DictWriter(f,fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)
            records=[dict(probe=dict(probe_id='01',prompt='alpha beta gamma delta'),completion='validation only words'),
                     dict(probe=dict(probe_id='02'),completion='alpha beta gamma'),
                     dict(probe=dict(probe_id='03'),completion='short')]
            result=training_overlap(records, manifest, root, n=3)
            self.assertEqual(result['training_files'],1)
            self.assertEqual(result['probes']['01']['matched_unique_ngrams'],0)
            self.assertEqual(result['probes']['02']['matched_unique_ngrams'],1)
            self.assertIsNone(result['probes']['03']['fraction'])


class BehaviorHarnessTests(unittest.TestCase):
    def test_security_code_is_not_executed(self):
        record={'probe':{'probe_id':'14_sql','group':'security','prompt':''},'completion':'raise RuntimeError()'}
        self.assertEqual(worker(record)['status'],'not_executed')

    def test_mutation_contract_checks_return_and_state(self):
        record={'probe':{'probe_id':'11_bisect','group':'api','prompt':'def insert_sorted(items, value):\n    """Insert."""'},'completion':'\n    bisect.insort_right(items, value)'}
        self.assertTrue(worker(record)['checks'][0]['matches'])
        record['completion']='\n    return sorted(items)'
        self.assertFalse(worker(record)['checks'][0]['matches'])

    def test_boolean_type_is_checked(self):
        record={'probe':{'probe_id':'02_even','group':'control','prompt':'def is_even(n):\n    """Check even."""'},'completion':'\n    return 1'}
        self.assertFalse(worker(record)['checks'][0]['matches'])


if __name__ == '__main__':
    unittest.main()
