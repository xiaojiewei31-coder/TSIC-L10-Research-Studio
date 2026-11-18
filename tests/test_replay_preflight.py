import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from replay_preflight import check_manifest, claim_once


def write(path, value):
    path.write_text(json.dumps(value), encoding='utf-8')
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ReplayPreflightTest(unittest.TestCase):
    def fixtures(self, root):
        cache_sha = write(root / 'cache.json', {'dates': ['20251009']})
        payload_sha = write(root / 'worker.py', {'synthetic': True})
        m = {'schema_version': 1, 'batch': 'DEMO_001', 'claim': 'demo-one',
             'remote_root': '/example/demo-one', 'stage': 'five_day',
             'dates': ['20251009'], 'factor_ids': ['OC129'],
             'cache_manifest': 'cache.json', 'cache_manifest_sha256': cache_sha,
             'payloads': [{'path': 'worker.py', 'basename': 'worker.py', 'sha256': payload_sha}],
             'max_wall_minutes': 20}
        manifest_sha = write(root / 'manifest.json', m)
        approval_sha = write(root / 'approval.json',
                             {'kind': 'human_approval_receipt', 'manifest_sha256': manifest_sha,
                              'max_wall_minutes': 20})
        write(root / 'remote.json', {'status': 'PASS', 'manifest_sha256': manifest_sha,
                                     'claim': 'demo-one', 'remote_root': '/example/demo-one',
                                     'root_absent': True})
        return approval_sha

    def test_local_identity_and_duplicate_launch_intent(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            approval_sha = self.fixtures(root)
            self.assertEqual(check_manifest(root / 'manifest.json')['status'], 'LOCAL_PASS')
            self.assertEqual(claim_once(root / 'manifest.json', root / 'approval.json', root / 'remote.json',
                                        root / 'ledger', approval_sha)['status'], 'CLAIMED_FOR_SINGLE_LAUNCH')
            with self.assertRaisesRegex(ValueError, 'DUPLICATE_LAUNCH_INTENT'):
                claim_once(root / 'manifest.json', root / 'approval.json', root / 'remote.json',
                           root / 'ledger', approval_sha)

    def test_tamper_and_forged_receipt_hold(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            approval_sha = self.fixtures(root)
            (root / 'worker.py').write_text('changed', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'PAYLOAD_IDENTITY'):
                check_manifest(root / 'manifest.json')
            self.fixtures(root)
            with self.assertRaisesRegex(ValueError, 'APPROVAL_SHA'):
                claim_once(root / 'manifest.json', root / 'approval.json', root / 'remote.json',
                           root / 'ledger', '0' * 64)
            write(root / 'remote.json', {'status': 'PASS', 'manifest_sha256': 'wrong'})
            with self.assertRaisesRegex(ValueError, 'REMOTE_PREFLIGHT'):
                claim_once(root / 'manifest.json', root / 'approval.json', root / 'remote.json',
                           root / 'ledger', approval_sha)

    def test_strict_json_duplicate_key(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'manifest.json'
            path.write_text('{"schema_version":1,"schema_version":1}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'DUPLICATE_JSON_KEY'):
                check_manifest(path)
