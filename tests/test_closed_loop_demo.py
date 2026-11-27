import copy
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from closed_loop_demo import build, evaluation_days
from verify_synthetic_39d import verify


class ClosedLoopTest(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / 'examples' / 'synthetic_product_input.json').read_bytes()
        self.spec = json.loads(self.raw)

    def test_39_day_closure_and_independent_mismatch(self):
        result = build(self.spec, self.raw)
        self.assertEqual(result['independent_verification']['status'], 'PASS')
        self.assertEqual(len(result['evaluation_ic']), 39)
        changed = copy.deepcopy(result)
        changed['evaluation_ic'][0]['ic'] += 0.01
        self.assertEqual(verify(self.spec['days'], evaluation_days(self.spec), changed)['status'], 'HOLD')

    def test_missing_synthetic_approval_holds(self):
        changed = copy.deepcopy(self.spec)
        changed.pop('demo_approval_39d')
        with self.assertRaisesRegex(ValueError, 'SYNTHETIC_APPROVAL_HOLD'):
            build(changed, self.raw)


if __name__ == '__main__':
    unittest.main()
