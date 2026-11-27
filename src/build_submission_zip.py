"""Package this existing project, including full .git history and excluding private runs."""
import argparse
import re
import subprocess
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SECRET = re.compile(rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|(?i:password|api[_-]?key)\s*[:=]\s*["\']?[A-Za-z0-9_./+=-]{8,}')
INTERNAL_LOCATION = re.compile(
    rb'/home/' + rb'wxt|C:[\\/]Users[\\/]' + rb'xiaoj|'
    + rb'(?i:jdbc:[A-Za-z0-9]|postgres(?:ql)?://[A-Za-z0-9]|mysql://[A-Za-z0-9]|clickhouse://[A-Za-z0-9]|ssh\s+[^\r\n]+@)'
)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def check_history():
    if git('status', '--porcelain').strip():
        raise ValueError('GIT_NOT_CLEAN: commit final changes before packaging')
    if git('rev-parse', '--is-shallow-repository').strip() != b'false':
        raise ValueError('SHALLOW_HISTORY')
    if int(git('rev-list', '--count', 'HEAD')) < 2:
        raise ValueError('INSUFFICIENT_HISTORY')
    tracked = [x.decode('utf-8') for x in git('ls-files', '-z').split(b'\0') if x]
    for name in tracked:
        if Path(name).suffix.lower() in {'.npz', '.parquet', '.feather', '.db', '.sqlite'} or '.env' in Path(name).name:
            raise ValueError('PRIVATE_DATA_PATH:' + name)
        data = (ROOT / name).read_bytes()
        if SECRET.search(data) or INTERNAL_LOCATION.search(data):
            raise ValueError('SENSITIVE_PATTERN:' + name)
    # Inspect every historical blob too, not just the current checkout.
    for record in set(git('rev-list', '--objects', '--all').decode().splitlines()):
        ident, *historical_path = record.split(' ', 1)
        if historical_path and Path(historical_path[0]).suffix.lower() in {'.npz', '.parquet', '.feather', '.db', '.sqlite'}:
            raise ValueError('PRIVATE_DATA_IN_GIT_HISTORY:' + historical_path[0])
        if git('cat-file', '-t', ident).strip() != b'blob':
            continue
        data = git('cat-file', '-p', ident)
        if SECRET.search(data) or INTERNAL_LOCATION.search(data):
            raise ValueError('SENSITIVE_IN_GIT_HISTORY:' + ident)
    return tracked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    output = args.output.resolve()
    if output.name != '23300660020-aic.zip' or ROOT in output.parents:
        raise ValueError('OUTPUT_NAME_OR_LOCATION')
    tracked = check_history()
    # Include exactly committed project files and the complete local .git directory.
    # Ignored or untracked files (including local run evidence) never enter the ZIP.
    files = [ROOT / name for name in tracked]
    files += [p for p in (ROOT / '.git').rglob('*') if p.is_file()]
    if not any(p.relative_to(ROOT).as_posix() == '.git/HEAD' for p in files):
        raise ValueError('GIT_HEAD_MISSING')
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in files:
            z.write(path, ROOT.name + '/' + path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None:
            raise ValueError('ZIP_CRC_FAILED')
        names = set(z.namelist())
        for name in tracked:
            if ROOT.name + '/' + name.replace('\\', '/') not in names:
                raise ValueError('TRACKED_FILE_MISSING:' + name)
        if ROOT.name + '/.git/HEAD' not in names:
            raise ValueError('GIT_HISTORY_MISSING')
    print(f'ZIP_OK {output} files={len(files)} commits={int(git("rev-list", "--count", "HEAD"))}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print('HOLD: ' + str(exc), file=sys.stderr)
        sys.exit(2)
