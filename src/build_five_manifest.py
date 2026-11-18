"""Construct a reviewable five-day replay manifest from local payload bytes."""
import argparse
import hashlib
import json
from pathlib import Path


NAMES = ('run_cached_decomp.py', 'oc159_oc161_factors.py', 'cached_screen.py',
         'mechanism_screen_oc131_oc138.py', 'REPLAY_SPEC.md', 'launch_five.sh',
         'remote_preflight.py')
DATES = ('20251009', '20251010', '20251013', '20251014', '20251015')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--source-cache-manifest', type=Path, required=True)
    ap.add_argument('--remote-root', required=True)
    ap.add_argument('--claim', required=True)
    ap.add_argument('--max-wall-minutes', type=int, required=True)
    args = ap.parse_args()
    base = Path(__file__).resolve().parent / 'replay5d'
    files = []
    for name in NAMES:
        path = base / name
        files.append({'path': str(path.resolve()), 'basename': name, 'sha256': sha(path)})
    m = {'schema_version': 1, 'batch': 'COURSE_OC67_OC113_OC129_OC159_V1',
         'claim': args.claim, 'remote_root': args.remote_root, 'stage': 'five_day',
         'dates': list(DATES), 'factor_ids': ['OC67', 'OC113', 'OC129', 'OC159'],
         'cache_manifest': str(args.source_cache_manifest.resolve()),
         'cache_manifest_sha256': sha(args.source_cache_manifest),
         'payloads': files, 'max_wall_minutes': args.max_wall_minutes}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(m, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({'manifest': str(args.output), 'sha256': sha(args.output),
                      'payload_count': len(files)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
