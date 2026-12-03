"""Adversarial checks against the frozen real case; no mirrored statistics."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('independent_case_verifier', ROOT / 'src/verify_agent_case.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class QualityVerificationTests(unittest.TestCase):
    def setUp(self):
        self.request = (ROOT / 'agent_case/customer_request.json').read_bytes()
        self.source = (ROOT / 'examples/synthetic_product_input.json').read_bytes()
        self.plan = (ROOT / 'agent_case/research_plan.json').read_bytes()
        self.metrics = json.loads((ROOT / 'agent_case/computed_metrics.json').read_bytes())

    def verify(self, metrics=None, source=None):
        return module.verify(self.request, self.source if source is None else source, self.plan, self.metrics if metrics is None else metrics)

    def test_frozen_case_passes(self):
        self.assertEqual(self.verify()['status'], 'PASS')

    def test_changed_daily_metric_is_rejected(self):
        changed = copy.deepcopy(self.metrics)
        changed['daily_ic'][0]['pearson'] -= .001
        result = self.verify(changed)
        self.assertEqual(result['status'], 'HOLD')
        self.assertIn('daily IC and counts', [c['check'] for c in result['checks'] if not c['passed']])

    def test_removed_duplicate_is_rejected(self):
        changed = copy.deepcopy(self.metrics)
        changed['duplicate_references'] = []
        self.assertEqual(self.verify(changed)['status'], 'HOLD')

    def test_input_identity_change_rejected_even_if_numbers_unchanged(self):
        source = json.loads(self.source)
        source['factor_id'] = 'OTHER_ID'
        self.assertEqual(self.verify(source=json.dumps(source).encode())['status'], 'HOLD')

    def test_pooled_correlation_and_final_decision_tampering(self):
        for key in ('correlation', 'decision', 'count', 'threshold'):
            with self.subTest(key=key):
                changed = copy.deepcopy(self.metrics)
                if key == 'correlation':
                    changed['pooled_reference_correlations']['SYN_LINEAR_REFERENCE']['pearson'] = .89
                elif key == 'decision':
                    changed['decision'] = 'CONTINUE_LIMITED_RESEARCH'
                elif key == 'count':
                    changed['pooled_reference_correlations']['SYN_LINEAR_REFERENCE']['n_common'] = 24
                else:
                    changed['dedup_threshold'] = 1.01
                self.assertEqual(self.verify(changed)['status'], 'HOLD')


if __name__ == '__main__':
    unittest.main()
