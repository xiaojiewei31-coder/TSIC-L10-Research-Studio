"""Reproducible offline end-to-end workflow."""
import json
import tempfile
from pathlib import Path
from core import Controller, compute, read, sha, write
from independent_verify import verify


def run():
    project = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        spec = project / 'examples' / 'synthetic_spec.json'
        c = Controller(root, spec)
        c.init()
        checks = []
        try:
            c.start('compute')
        except ValueError as e:
            checks.append(str(e))
        c.start('spec')
        resumed = c.state()['running']
        try:
            c.start('spec')
        except ValueError as e:
            checks.append(str(e))
        write(root / 'spec_record.json', {'spec_sha': sha(spec)})
        c.complete('spec', root / 'spec_record.json')
        c.start('approval')
        write(root / 'approval.json', {'synthetic_only': True, 'spec_sha': sha(spec), 'scope': 'offline-demo'})
        c.complete('approval', root / 'approval.json')
        rows = [{'day': day, 'time': i, 'mid': 100 + offset + i / 10}
                for day, offset in [('SYN_DAY_1', 0), ('SYN_DAY_2', 2)] for i in range(13)]
        write(root / 'input.json', rows)
        c.start('compute')
        write(root / 'result.json', compute(rows))
        c.complete('compute', root / 'result.json')
        c.start('verify')
        verdict = verify(read(root / 'input.json'), read(root / 'result.json'))
        write(root / 'verification.json', verdict)
        c.complete('verify', root / 'verification.json')
        c.start('register')
        write(root / 'registration.json', {'kind': 'synthetic', 'result_sha': sha(root / 'result.json'),
                                            'verification_sha': sha(root / 'verification.json')})
        c.complete('register', root / 'registration.json')
        evidence = {'kind': 'synthetic_only', 'recovered_running_state': resumed,
                    'rejections': checks, 'verdict': verdict, 'final_stage': c.state()['stage'],
                    'events': c.state()['events']}
        write(project / 'examples' / 'demo_evidence.json', evidence)
        print(json.dumps(evidence, ensure_ascii=False))


if __name__ == '__main__':
    run()
