#!/usr/bin/env bash
set -euo pipefail

MANIFEST=${1:?manifest path}
APPROVAL=${2:?approval receipt path}
STAGE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PYTHON=python3

"$PYTHON" - "$MANIFEST" "$APPROVAL" "$STAGE" <<'PY'
import hashlib, json, pathlib, sys
manifest, approval, stage = map(pathlib.Path, sys.argv[1:])
m = json.loads(manifest.read_text())
a = json.loads(approval.read_text())
mh = hashlib.sha256(manifest.read_bytes()).hexdigest()
assert a.get('kind') == 'human_approval_receipt' and a.get('manifest_sha256') == mh, 'APPROVAL_IDENTITY'
assert a.get('max_wall_minutes', 0) >= m['max_wall_minutes'], 'APPROVAL_BUDGET'
assert m['stage'] == 'five_day' and not pathlib.Path(m['remote_root']).exists(), 'ROOT_EXISTS_OR_STAGE'
source = stage / 'source_cache_manifest.json'
assert hashlib.sha256(source.read_bytes()).hexdigest() == m['cache_manifest_sha256'], 'CACHE_MANIFEST_SHA'
cache = pathlib.Path(json.loads(source.read_text())['root'])
assert cache.is_dir(), 'CACHE_ROOT_MISSING'
for item in m['payloads']:
    p = stage / item['basename']
    assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == item['sha256'], item['basename']
print('PREFLIGHT_PASS')
PY

ROOT=$($PYTHON -c 'import json,sys;print(json.load(open(sys.argv[1]))["remote_root"])' "$MANIFEST")
CLAIM=$($PYTHON -c 'import json,sys;print(json.load(open(sys.argv[1]))["claim"])' "$MANIFEST")
CACHE=$($PYTHON -c 'import json,sys;print(json.load(open(sys.argv[1]))["root"])' "$STAGE/source_cache_manifest.json")
MINUTES=$($PYTHON -c 'import json,sys;print(json.load(open(sys.argv[1]))["max_wall_minutes"])' "$MANIFEST")
mkdir "$ROOT"
printf '%s\n' "$CLAIM" > "$ROOT/CLAIM"
cp "$MANIFEST" "$ROOT/payload_manifest.json"
cp "$APPROVAL" "$ROOT/APPROVAL.json"
(
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
  if timeout -k 30s "${MINUTES}m" "$PYTHON" -B "$STAGE/run_cached_decomp.py" run --root "$ROOT" --cache-root "$CACHE" --spec "$STAGE/REPLAY_SPEC.md" > "$ROOT/run.log" 2>&1; then
    code=0
  else
    code=$?
  fi
  printf '%s\n' "$code" > "$ROOT/REMOTE_EXIT.tmp"
  mv "$ROOT/REMOTE_EXIT.tmp" "$ROOT/REMOTE_EXIT"
) </dev/null >/dev/null 2>&1 &
pid=$!
printf '%s\n' "$pid" > "$ROOT/RUN_PID"
printf 'LAUNCHED pid=%s root=%s\n' "$pid" "$ROOT"
