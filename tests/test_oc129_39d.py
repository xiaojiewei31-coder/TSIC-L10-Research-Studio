import csv
import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/replay39d'))
import run_oc129 as producer
import verify_oc129 as independent


class OC129ReplayTest(unittest.TestCase):
    def test_worker_validates_archive_sha_with_one_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shard = root / '20251103_1_0'
            shard.mkdir()
            archive = shard / 'stocks.zip'
            with zipfile.ZipFile(archive, 'w') as packed:
                packed.writestr('fixture', b'fixture')
            task = ['20251103', 1, 0, 0, 0]
            identity = {'synthetic': True}
            producer.atomic_json(shard / 'manifest.json', {'identity': identity, 'task': task,
                'files': {'stocks.zip': {'size': archive.stat().st_size,
                                         'sha256': hashlib.sha256(archive.read_bytes()).hexdigest()}}})
            shared = {'session_id': np.ones(12, dtype=np.int64),
                      'book_valid': np.ones(12, dtype=bool)}
            episodes = {'interval': np.array([1]), 'active_side': np.array([0]),
                        'q_pre': np.array([100.]), 'x_pre': np.array([40.]),
                        'c_pre': np.array([20.]), 'rpost': np.array([20.]),
                        'weight': np.array([1.])}
            old = (producer.FOUNDATION, producer.CACHE, producer.SOURCE_IDENTITY)
            try:
                producer.FOUNDATION = SimpleNamespace(decode=lambda raw: {
                    'shared': shared, 'episodes': episodes, 'label': np.arange(12.)})
                producer.CACHE, producer.SOURCE_IDENTITY = root, identity
                self.assertEqual(producer.worker(task)['stat'][0], 1)
                archive.write_bytes(archive.read_bytes() + b'corrupt')
                with self.assertRaisesRegex(ValueError, 'CACHE_SIZE_HOLD'):
                    producer.worker(task)
            finally:
                producer.FOUNDATION, producer.CACHE, producer.SOURCE_IDENTITY = old

    def test_oc129_single_column_anchor_mirror_and_scale(self):
        label = np.zeros(12)
        shared = {'session_id': np.ones(12, dtype=np.int64),
                  'book_valid': np.ones(12, dtype=bool)}
        episodes = {'interval': np.array([1]), 'active_side': np.array([0]),
                    'q_pre': np.array([100.]), 'x_pre': np.array([40.]),
                    'c_pre': np.array([20.]), 'rpost': np.array([20.]),
                    'weight': np.array([1.])}
        value = producer.project_oc129(shared, episodes, label)
        self.assertAlmostEqual(value[1], .5)
        self.assertTrue(np.isnan(value[0]))
        mirrored = dict(episodes, active_side=np.array([1]))
        self.assertAlmostEqual(producer.project_oc129(shared, mirrored, label)[1], -.5)
        scaled = dict(episodes)
        for key in ('q_pre', 'x_pre', 'c_pre', 'rpost'):
            scaled[key] = episodes[key] * 3
        np.testing.assert_allclose(value, producer.project_oc129(shared, scaled, label), equal_nan=True)

    def test_oc129_empty_episodes_preserve_missing_factor(self):
        label = np.zeros(12)
        shared = {'session_id': np.ones(12, dtype=np.int64),
                  'book_valid': np.ones(12, dtype=bool)}
        episodes = {key: np.array([], dtype=np.int64) for key in
                    ('interval', 'active_side', 'q_pre', 'x_pre', 'c_pre', 'rpost', 'weight')}
        value = producer.project_oc129(shared, episodes, label)
        self.assertEqual(value.dtype, np.dtype(float))
        self.assertTrue(np.isnan(value).all())

    def test_finalizer_and_independent_recompute(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contract = root / 'payload_manifest.json'
            components = {'runner_sha256': 'runner-synthetic',
                          'cache_manifest_sha256': 'cache-synthetic',
                          'foundation_sha256': 'foundation-synthetic',
                          'factor_sha256': 'factor-synthetic'}
            contract.write_text(json.dumps({'claim': 'synthetic-oc129',
                                            'max_wall_minutes': 60, **components}), encoding='utf-8')
            identity = {'claim': 'synthetic-oc129',
                        'contract_sha256': hashlib.sha256(contract.read_bytes()).hexdigest(),
                        **components}
            producer.atomic_json(root / 'APPROVAL.json', {'kind': 'human_approval_receipt',
                'manifest_sha256': identity['contract_sha256'], 'factor_ids': ['OC129'],
                'max_wall_minutes': 60})
            (root / 'CLAIM').write_text('synthetic-oc129\n', encoding='utf-8')
            (root / 'REMOTE_EXIT').write_text('0\n', encoding='utf-8')
            (root / 'COMPLETE').write_text('PASS\n', encoding='utf-8')
            daily = {}
            (root / 'daily_stats').mkdir()
            (root / 'shard_stats').mkdir()
            for index, date in enumerate(producer.DATES):
                x = np.array([0., 1., 2., 3.])
                y = np.array([0., 1., 2., 3. + index / 20])
                s = [v * 8 for v in producer.stat(x, y)]
                ic = producer.corr(s)
                for ex in (1, 2):
                    for part in range(4):
                        task = [date, ex, 0, 0, part]
                        item = {'task': task, 'stocks': 1, 'label_n': 4, 'finite': 4,
                                'inf': 0, 'minimum': 0., 'maximum': 3.,
                                'stat': producer.stat(x, y)}
                        producer.atomic_json(root / 'shard_stats' / f'{date}_{ex}_{part}.json',
                                             {'identity': identity, 'item': item})
                day = {'date': date, 'identity': identity, 'shards': [f'{date}_{ex}_{part}' for ex in (1, 2) for part in range(4)],
                       'stocks': 8, 'label_n': 32, 'n_common': 32, 'finite': 32,
                       'inf': 0, 'minimum': 0., 'maximum': 3., 'stat': s,
                       'ic': ic, 'coverage': 1., 'dq_pass': False}
                daily[date] = day
                producer.atomic_json(root / 'daily_stats' / f'{date}.json', day)
            producer.finalize(root, daily, identity)
            producer.atomic_json(root / 'RUN_STATE.json', {'status': 'COMPLETE', 'validation': 'PASS',
                'identity': identity, 'completed_shards': 312, 'errors': 0,
                'completed_dates': list(producer.DATES)})
            self.assertEqual(independent.verify(root)['status'], 'PASS')
            path = root / 'result/ic_daily.csv'
            with path.open(newline='', encoding='utf-8') as stream:
                rows = list(csv.DictReader(stream))
            rows[0]['ic'] = '0.123'
            with path.open('w', newline='', encoding='utf-8') as stream:
                writer = csv.DictWriter(stream, rows[0].keys())
                writer.writeheader(); writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, 'DAILY_IC_HOLD'):
                independent.verify(root)


if __name__ == '__main__':
    unittest.main()
