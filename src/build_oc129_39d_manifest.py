"""Build the private, reviewable OC129 39-day execution contract."""
import argparse
import hashlib
import json
from pathlib import Path

from replay39d.run_oc129 import DATES


ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--root', required=True)
    p.add_argument('--claim', required=True)
    p.add_argument('--cache-root', required=True)
    p.add_argument('--cache-manifest-sha256', required=True)
    p.add_argument('--foundation-dir', required=True)
    p.add_argument('--foundation-sha256', required=True)
    p.add_argument('--factor-dir', required=True)
    p.add_argument('--factor-sha256', required=True)
    p.add_argument('--frozen-source-dir', required=True)
    p.add_argument('--workers', type=int, default=32)
    p.add_argument('--max-wall-minutes', type=int, required=True)
    a = p.parse_args()
    if a.workers < 1 or a.max_wall_minutes < 1:
        raise ValueError('BUDGET_HOLD')
    manifest = {'schema_version': 1, 'stage': 'oc129_39d_cache',
                'batch': 'COURSE_OC129_39D_REPLAY_V1', 'factor_ids': ['OC129'],
                'dates': list(DATES), 'root': a.root, 'claim': a.claim,
                'cache_root': a.cache_root, 'cache_manifest_sha256': a.cache_manifest_sha256.lower(),
                'foundation_dir': a.foundation_dir, 'foundation_sha256': a.foundation_sha256.lower(),
                'factor_dir': a.factor_dir, 'factor_sha256': a.factor_sha256.lower(),
                'frozen_source_dir': a.frozen_source_dir,
                'runner_sha256': sha(ROOT / 'src/replay39d/run_oc129.py'),
                'launcher_sha256': sha(ROOT / 'src/replay39d/launch_oc129.sh'),
                'spec_sha256': sha(ROOT / 'OC129_39D_REPLAY_SPEC.md'),
                'five_day_decision_sha256': sha(ROOT / 'runs/five_day_terminal/result/screen_decision.json'),
                'five_day_verification_sha256': sha(ROOT / 'runs/five_day_terminal/local_verification.json'),
                'workers': a.workers, 'max_wall_minutes': a.max_wall_minutes,
                'paid_api_budget_cny': 0}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(manifest, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'sha256': sha(a.output), 'factor_ids': ['OC129'],
                      'days': len(DATES), 'workers': a.workers,
                      'max_wall_minutes': a.max_wall_minutes}, ensure_ascii=False))


if __name__ == '__main__':
    main()
