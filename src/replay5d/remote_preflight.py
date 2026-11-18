"""Read-only remote identity check; never creates a business root."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', type=Path, required=True)
    args = ap.parse_args()
    manifest = args.manifest.resolve(strict=True)
    m = json.loads(manifest.read_text())
    stage = manifest.parent
    source_path = stage / 'source_cache_manifest.json'
    assert sha(source_path) == m['cache_manifest_sha256'], 'SOURCE_MANIFEST_SHA'
    source = json.loads(source_path.read_text())
    assert source['dates'] == m['dates'] and source['identity']['schema'] == 'impact-cache-v1', 'SOURCE_IDENTITY'
    cache = Path(source['root'])
    assert cache.is_dir(), 'CACHE_ROOT'
    for date in m['dates']:
        assert len(list((cache / 'shards').glob(date + '_*.json'))) == 8, 'SHARD_CLOSURE:' + date
    for payload in m['payloads']:
        assert sha(stage / payload['basename']) == payload['sha256'], 'PAYLOAD_SHA:' + payload['basename']
    assert not Path(m['remote_root']).exists(), 'ROOT_EXISTS'
    print(json.dumps({'status': 'PASS', 'manifest_sha256': sha(manifest),
                      'claim': m['claim'], 'remote_root': m['remote_root'], 'root_absent': True},
                     allow_nan=False))


if __name__ == '__main__':
    main()
