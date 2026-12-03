"""Verify archived handoff integrity, not model execution or customer acceptance."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / 'agent_case/delivery_manifest.json').read_text())
    for relative, expected in manifest['artifact_sha256'].items():
        path = (ROOT / relative).resolve()
        if ROOT not in path.parents or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('HANDOFF_IDENTITY_HOLD:' + relative)
    delivery = json.loads((ROOT / 'agent_case/report_delivery.json').read_text())
    for relative, expected in delivery['input_file_sha256'].items():
        path = (ROOT / relative).resolve()
        if ROOT not in path.parents or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('REPORT_SOURCE_HOLD:' + relative)
    if delivery['owner_acceptance'] != 'PENDING_OWNER_REVIEW':
        raise ValueError('REPORT_OWNER_STATE_HOLD')
    execution = json.loads((ROOT / 'agent_case/team_execution.json').read_text())
    expected_names = ['/root/research_analyst', '/root/quality_reviewer', '/root/client_reporter']
    if ([a['task_name'] for a in execution['agents']] != expected_names or
            any(a['state'] != 'COMPLETED' for a in execution['agents'])):
        raise ValueError('HANDOFF_COMPLETENESS_HOLD')
    if manifest['owner_acceptance'] != 'PENDING_OWNER_REVIEW' or execution['owner_acceptance'] != 'PENDING_OWNER_REVIEW':
        raise ValueError('OWNER_STATE_HOLD')
    print(json.dumps({'status': 'ARCHIVED_HANDOFF_INTEGRITY_PASS',
                      'artifacts': len(manifest['artifact_sha256']),
                      'scope': 'Checks archived file hashes and recorded completion; does not rerun or authenticate model calls.',
                      'owner_acceptance': 'PENDING_OWNER_REVIEW'}))


if __name__ == '__main__':
    main()
