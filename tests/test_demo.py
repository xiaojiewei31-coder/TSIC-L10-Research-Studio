import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from core import Controller, compute, read, sha, write
from independent_verify import verify
from preflight_sources import inspect


class WorkflowTest(unittest.TestCase):
    def test_source_preflight_rejects_missing_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(inspect(Path(d))['status'], 'HOLD')

    def test_gate_resume_and_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            spec = ROOT / 'examples' / 'synthetic_spec.json'
            c = Controller(root, spec)
            c.init()
            with self.assertRaisesRegex(ValueError, 'STAGE_ORDER'):
                c.start('compute')
            c.start('spec')
            self.assertTrue(Controller(root, spec).state()['running'])
            with self.assertRaisesRegex(ValueError, 'DUPLICATE_START'):
                c.start('spec')
            write(root / 'record.json', {'sha': sha(spec)})
            c.complete('spec', root / 'record.json')
            c.start('approval')
            write(root / 'bad.json', {'synthetic_only': True, 'spec_sha': 'wrong'})
            with self.assertRaisesRegex(ValueError, 'APPROVAL_HOLD'):
                c.complete('approval', root / 'bad.json')
            write(root / 'record.json', {'changed': True})
            with self.assertRaisesRegex(ValueError, 'EVIDENCE_HOLD'):
                c.state()

    def test_past_only_and_independent_recompute(self):
        rows = [{'day': day, 'time': i, 'mid': base + i}
                for day, base in [('A', 100), ('B', 110)] for i in range(12)]
        result = compute(rows)
        self.assertEqual(len(result), 12)
        self.assertEqual(result[0]['baseline_days'], ['A'])
        self.assertEqual(verify(rows, result)['status'], 'PASS')
        result[0]['factor'] += 1
        self.assertEqual(verify(rows, result)['status'], 'HOLD')


if __name__ == '__main__':
    unittest.main()
