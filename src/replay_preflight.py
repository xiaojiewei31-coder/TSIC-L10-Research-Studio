"""Local identity gate for a cached TSIC replay. Never connects to a remote host."""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def strict_json(path):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('DUPLICATE_JSON_KEY:' + key)
            out[key] = value
        return out
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('NONFINITE_JSON:' + value)))


def hexsha(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-fA-F]{64}', value) is not None


def local_path(base, value):
    if not isinstance(value, str) or not value or '\x00' in value:
        raise ValueError('BAD_PATH')
    path = Path(value)
    return path if path.is_absolute() else base / path


def check_manifest(manifest_path):
    manifest_path = Path(manifest_path).resolve(strict=True)
    m = strict_json(manifest_path)
    required = {'schema_version', 'batch', 'claim', 'remote_root', 'stage', 'dates',
                'factor_ids', 'cache_manifest', 'cache_manifest_sha256', 'payloads', 'max_wall_minutes'}
    if set(m) != required or m['schema_version'] != 1:
        raise ValueError('MANIFEST_SCHEMA_HOLD')
    if not re.fullmatch(r'[A-Za-z0-9_-]{3,80}', m['batch']):
        raise ValueError('BATCH_ID_HOLD')
    if not re.fullmatch(r'[A-Za-z0-9_-]{3,100}', m['claim']):
        raise ValueError('CLAIM_HOLD')
    if m['stage'] not in ('five_day', 'thirty_nine_day'):
        raise ValueError('STAGE_HOLD')
    if not isinstance(m['remote_root'], str) or not m['remote_root'].startswith('/example/') or '..' in Path(m['remote_root']).parts:
        raise ValueError('REMOTE_ROOT_HOLD')
    if not isinstance(m['max_wall_minutes'], int) or not 1 <= m['max_wall_minutes'] <= 360:
        raise ValueError('BUDGET_HOLD')
    if not isinstance(m['dates'], list) or not m['dates'] or len(m['dates']) != len(set(m['dates'])):
        raise ValueError('DATES_HOLD')
    if any(not isinstance(d, str) or not re.fullmatch(r'20\d{6}', d) for d in m['dates']):
        raise ValueError('DATES_HOLD')
    if not isinstance(m['factor_ids'], list) or not m['factor_ids'] or len(m['factor_ids']) != len(set(m['factor_ids'])):
        raise ValueError('FACTORS_HOLD')
    allowed = {'OC67', 'OC113', 'OC129', 'OC159'}
    if not set(m['factor_ids']) <= allowed:
        raise ValueError('FACTORS_HOLD')
    if not hexsha(m['cache_manifest_sha256']):
        raise ValueError('CACHE_SHA_HOLD')
    cache = local_path(manifest_path.parent, m['cache_manifest'])
    if not cache.is_file() or digest(cache).lower() != m['cache_manifest_sha256'].lower():
        raise ValueError('CACHE_IDENTITY_HOLD')
    c = strict_json(cache)
    if sorted(c.get('dates', [])) != sorted(m['dates']):
        raise ValueError('CACHE_DATES_HOLD')
    if not isinstance(m['payloads'], list) or not m['payloads']:
        raise ValueError('PAYLOAD_HOLD')
    seen = set()
    for item in m['payloads']:
        if set(item) != {'path', 'sha256', 'basename'} or not hexsha(item['sha256']):
            raise ValueError('PAYLOAD_SCHEMA_HOLD')
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', item['basename']) or item['basename'] in seen:
            raise ValueError('PAYLOAD_BASENAME_HOLD')
        seen.add(item['basename'])
        path = local_path(manifest_path.parent, item['path'])
        if path.name != item['basename'] or not path.is_file() or digest(path).lower() != item['sha256'].lower():
            raise ValueError('PAYLOAD_IDENTITY_HOLD:' + item['basename'])
    return {'status': 'LOCAL_PASS', 'manifest_sha256': digest(manifest_path),
            'cache_manifest_sha256': digest(cache), 'payload_count': len(seen),
            'batch': m['batch'], 'stage': m['stage'], 'claim': m['claim'],
            'remote_root': m['remote_root']}


def claim_once(manifest_path, approval_path, remote_check_path, ledger_dir, trusted_approval_sha):
    """Reserve one local launch intent; remote identity and actual launch remain separate."""
    result = check_manifest(manifest_path)
    if not hexsha(trusted_approval_sha) or digest(approval_path).lower() != trusted_approval_sha.lower():
        raise ValueError('APPROVAL_SHA_HOLD')
    approval = strict_json(approval_path)
    if approval.get('kind') != 'human_approval_receipt' or approval.get('manifest_sha256') != result['manifest_sha256']:
        raise ValueError('APPROVAL_IDENTITY_HOLD')
    if approval.get('max_wall_minutes', 0) < strict_json(manifest_path)['max_wall_minutes']:
        raise ValueError('APPROVAL_BUDGET_HOLD')
    remote = strict_json(remote_check_path)
    if remote != {'status': 'PASS', 'manifest_sha256': result['manifest_sha256'],
                  'claim': result['claim'], 'remote_root': result['remote_root'], 'root_absent': True}:
        raise ValueError('REMOTE_PREFLIGHT_HOLD')
    ledger_dir = Path(ledger_dir)
    ledger_dir.mkdir(parents=True, exist_ok=True)
    marker = ledger_dir / (result['batch'] + '_' + result['stage'] + '.json')
    try:
        with marker.open('x', encoding='utf-8') as stream:
            json.dump({'status': 'CLAIMED_FOR_SINGLE_LAUNCH', **result,
                       'approval_sha256': trusted_approval_sha.lower()}, stream, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        raise ValueError('DUPLICATE_LAUNCH_INTENT_HOLD')
    return {**result, 'status': 'CLAIMED_FOR_SINGLE_LAUNCH', 'ledger': str(marker)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--approval', type=Path)
    parser.add_argument('--trusted-approval-sha')
    parser.add_argument('--remote-check', type=Path)
    parser.add_argument('--ledger-dir', type=Path)
    args = parser.parse_args()
    try:
        if args.approval and args.trusted_approval_sha and args.remote_check and args.ledger_dir:
            result = claim_once(args.manifest, args.approval, args.remote_check,
                                args.ledger_dir, args.trusted_approval_sha)
        else:
            result = check_manifest(args.manifest)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
        return 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print('HOLD: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
