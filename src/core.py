"""Offline synthetic engine. Production market adapters are intentionally absent."""
import hashlib
import json
import math
import os
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(value, f, allow_nan=False, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def compute(rows):
    """Target day factor uses only earlier trading days and current visible midpoint."""
    days = sorted({r['day'] for r in rows})
    output = []
    for day in days:
        history = [r['mid'] for r in rows if r['day'] < day]
        if not history:
            continue
        baseline = sum(history) / len(history)
        session = sorted((r for r in rows if r['day'] == day), key=lambda r: r['time'])
        for i, row in enumerate(session):
            label = session[i + 10]['mid'] / row['mid'] - 1 if i + 10 < len(session) else None
            output.append({'day': day, 'time': row['time'], 'factor': row['mid'] / baseline - 1,
                           's10': label, 'baseline_days': sorted({r['day'] for r in rows if r['day'] < day})})
    return output


STAGES = ['spec', 'approval', 'compute', 'verify', 'register']


class Controller:
    def __init__(self, root, spec):
        self.root, self.spec = Path(root), Path(spec)
        self.state_file = self.root / 'state.json'

    def init(self):
        if self.state_file.exists():
            raise ValueError('DUPLICATE_BATCH')
        write(self.state_file, {'spec_sha': sha(self.spec), 'stage': 0, 'running': False,
                                'evidence': {}, 'events': ['init']})

    def state(self):
        s = read(self.state_file)
        if sha(self.spec) != s['spec_sha']:
            raise ValueError('IDENTITY_HOLD')
        for name, item in s['evidence'].items():
            if sha(self.root / item['path']) != item['sha']:
                raise ValueError('EVIDENCE_HOLD:' + name)
        return s

    def start(self, stage):
        s = self.state()
        if s['stage'] >= len(STAGES) or STAGES[s['stage']] != stage:
            raise ValueError('STAGE_ORDER_HOLD')
        if s['running']:
            raise ValueError('DUPLICATE_START_HOLD')
        s['running'] = True
        s['events'].append('start:' + stage)
        write(self.state_file, s)

    def complete(self, stage, evidence):
        s = self.state()
        if not s['running'] or STAGES[s['stage']] != stage:
            raise ValueError('STAGE_ORDER_HOLD')
        path = Path(evidence)
        if stage == 'approval':
            receipt = read(path)
            if receipt.get('synthetic_only') is not True or receipt.get('spec_sha') != s['spec_sha']:
                raise ValueError('APPROVAL_HOLD')
        if stage == 'verify' and read(path).get('status') != 'PASS':
            raise ValueError('VERIFY_HOLD')
        s['evidence'][stage] = {'path': str(path.relative_to(self.root)), 'sha': sha(path)}
        s['stage'] += 1
        s['running'] = False
        s['events'].append('complete:' + stage)
        write(self.state_file, s)
