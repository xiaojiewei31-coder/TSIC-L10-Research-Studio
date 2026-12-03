"""Offline course acceptance: real process boundary, fixed-baseline rejection, demos."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

from closed_loop_demo import build, evaluation_days
from verify_synthetic_39d import verify

if sys.version_info < (3, 10):
    raise SystemExit('Python 3.10+ required (statistics.correlation). Use Python 3.12 or a 3.10+ environment.')

ROOT = Path(__file__).resolve().parents[1]


def run():
    records = []
    for args in [['-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                 ['src/demo.py'], ['src/product_demo.py'], ['src/closed_loop_demo.py'],
                 ['src/agent_case_compute.py'], ['src/verify_agent_case.py'],
                 ['src/verify_agent_delivery.py']]:
        p = subprocess.run([sys.executable, *args], cwd=ROOT, text=True,
                           capture_output=True, timeout=60)
        records.append({'command': 'python3 ' + ' '.join(args), 'exit_code': p.returncode,
                        'stdout': p.stdout.replace(str(ROOT), '<PROJECT>'),
                        'stderr': p.stderr.replace(str(ROOT), '<PROJECT>')})
        if p.returncode:
            raise RuntimeError('COMMAND_FAILED:' + str(args))
    env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
    with tempfile.TemporaryDirectory() as temp:
        batch = Path(temp)
        spec = ROOT / 'examples' / 'synthetic_spec.json'
        # Process 1 persists running state and exits before completing spec.
        first = '''import sys
from pathlib import Path
from core import Controller
c=Controller(Path(sys.argv[1]),Path(sys.argv[2]))
c.init()
c.start('spec')
sys.exit(23)
'''
        p = subprocess.run([sys.executable, '-c', first, str(batch), str(spec)],
                           env=env, capture_output=True, text=True, timeout=15)
        assert p.returncode == 23, p.stderr
        before = (batch / 'state.json').read_bytes()
        second = '''import json,sys
from pathlib import Path
from core import Controller,write,sha
root,spec=Path(sys.argv[1]),Path(sys.argv[2])
c=Controller(root,spec)
assert c.state()['running'] is True
try:
 c.start('spec')
except ValueError as e:
 assert str(e)=='DUPLICATE_START_HOLD'
else:
 raise AssertionError('duplicate accepted')
write(root/'spec_record.json',{'spec_sha':sha(spec)})
c.complete('spec',root/'spec_record.json')
s=c.state()
assert s['stage']==1 and not s['running']
assert s['events'].count('start:spec')==1
print(json.dumps({'stage':s['stage'],'running':s['running'],'events':s['events']}))
'''
        q = subprocess.run([sys.executable, '-c', second, str(batch), str(spec)],
                           env=env, capture_output=True, text=True, timeout=15)
        assert q.returncode == 0, q.stderr
        recovery = {'first_exit': p.returncode, 'resume_exit': q.returncode,
                    'before_state_sha256': hashlib.sha256(before).hexdigest(),
                    'after_state': json.loads(q.stdout),
                    'scope': 'Two separate processes; persisted spec stage; duplicate start rejected. Not a remote crash test.'}
    raw = (ROOT / 'examples' / 'synthetic_product_input.json').read_bytes()
    spec_data = json.loads(raw)
    baseline = build(spec_data, raw)
    candidate = copy.deepcopy(baseline)
    candidate['evaluation_mean_ic'] += 0.1
    rejected = verify(spec_data['days'], evaluation_days(spec_data), candidate)
    assert rejected == {'status': 'HOLD', 'reason': 'MEAN_MISMATCH'}
    restored = verify(spec_data['days'], evaluation_days(spec_data), baseline)
    assert restored['status'] == 'PASS'
    result = {'kind': 'OFFLINE_SYNTHETIC_ACCEPTANCE',
              'executed_at_utc': datetime.now(timezone.utc).isoformat(),
              'python': sys.version.split()[0], 'commands': records,
              'recovery': recovery,
              'bounded_revision': {'fixed_input_sha256': hashlib.sha256(raw).hexdigest(),
                  'baseline': 'PASS', 'injected_change': 'reported mean IC +0.1; inputs and formula unchanged',
                  'candidate_verdict': rejected, 'restored_baseline_verdict': restored,
                  'scope': 'Fault injection and restore of in-memory artifact; not production code rollback.'},
              'status': 'PASS'}
    (ROOT / 'examples' / 'course_acceptance.json').write_text(
        json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2) + '\n')
    print('OFFLINE_COURSE_ACCEPTANCE_PASS: examples/course_acceptance.json')


if __name__ == '__main__':
    run()
