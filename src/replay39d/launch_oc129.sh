#!/usr/bin/env bash
set -euo pipefail

CONTRACT=${1:?contract.json}
APPROVAL=${2:?approval.json}
RUNNER=${3:?run_oc129.py}
SPEC=${4:?frozen specification}
PYTHON=${TSIC_PYTHON:-python3}

"$PYTHON" - "$CONTRACT" "$APPROVAL" "$RUNNER" "$SPEC" "$0" <<'PY'
import hashlib, json, pathlib, sys
contract, approval, runner, spec, launcher = map(pathlib.Path, sys.argv[1:])
c = json.loads(contract.read_text())
a = json.loads(approval.read_text())
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert c['stage'] == 'oc129_39d_cache' and c['factor_ids'] == ['OC129'], 'STAGE_OR_FACTOR_HOLD'
assert c['workers'] > 0 and c['max_wall_minutes'] > 0, 'BUDGET_HOLD'
assert a.get('kind') == 'human_approval_receipt' and a.get('manifest_sha256') == digest(contract), 'APPROVAL_HOLD'
assert a.get('max_wall_minutes', 0) >= c['max_wall_minutes'] and a.get('factor_ids') == ['OC129'], 'SCOPE_HOLD'
assert not pathlib.Path(c['root']).exists(), 'ROOT_EXISTS_HOLD'
assert digest(runner) == c['runner_sha256'], 'RUNNER_SHA_HOLD'
assert digest(spec) == c['spec_sha256'] and digest(launcher) == c['launcher_sha256'], 'PAYLOAD_SHA_HOLD'
cache = pathlib.Path(c['cache_root'])
assert digest(cache.parent / 'result/manifest.json') == c['cache_manifest_sha256'], 'CACHE_SHA_HOLD'
for key, directory, name in [('foundation_sha256', 'foundation_dir', 'foundation.py'),
                             ('factor_sha256', 'factor_dir', 'oc129_oc130_39_factors.py')]:
    assert digest(pathlib.Path(c[directory]) / name) == c[key], key
print('PREFLIGHT_PASS')
PY

ROOT=$($PYTHON -c 'import json,sys;print(json.load(open(sys.argv[1]))["root"])' "$CONTRACT")
CLAIM=$($PYTHON -c 'import json,sys;print(json.load(open(sys.argv[1]))["claim"])' "$CONTRACT")
MINUTES=$($PYTHON -c 'import json,sys;print(json.load(open(sys.argv[1]))["max_wall_minutes"])' "$CONTRACT")
export TSIC_FROZEN_SOURCE=$($PYTHON -c 'import json,sys;print(json.load(open(sys.argv[1]))["frozen_source_dir"])' "$CONTRACT")
mkdir "$ROOT"
printf '%s\n' "$CLAIM" > "$ROOT/CLAIM"
cp "$CONTRACT" "$ROOT/payload_manifest.json"
cp "$APPROVAL" "$ROOT/APPROVAL.json"
(
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
  if timeout -k 30s "${MINUTES}m" "$PYTHON" -B "$RUNNER" run --contract "$CONTRACT" > "$ROOT/run.log" 2>&1; then
    code=0
  else
    code=$?
  fi
  if [ "$code" -eq 124 ]; then
    "$PYTHON" - "$ROOT" <<'PY' || true
import json, os, pathlib, sys
root = pathlib.Path(sys.argv[1])
path = root / 'RUN_STATE.json'
if path.is_file():
    state = json.loads(path.read_text())
    if state.get('status') == 'RUNNING':
        state['status'] = 'TIMED_OUT'
        state['failure_class'] = 'BUDGET_TIMEOUT'
        tmp = path.with_suffix('.json.tmp')
        tmp.write_text(json.dumps(state, allow_nan=False, indent=2) + '\n')
        os.replace(tmp, path)
PY
  fi
  printf '%s\n' "$code" > "$ROOT/REMOTE_EXIT.tmp"
  mv "$ROOT/REMOTE_EXIT.tmp" "$ROOT/REMOTE_EXIT"
) </dev/null >/dev/null 2>&1 &
pid=$!
printf '%s\n' "$pid" > "$ROOT/RUN_PID"
printf 'LAUNCHED pid=%s claim=%s\n' "$pid" "$CLAIM"
