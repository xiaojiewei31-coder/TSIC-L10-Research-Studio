"""Check immutable historical specification identities before constructing a replay batch."""
import argparse
import hashlib
import json
import sys
from pathlib import Path


SOURCES = {
    'OC67_5d': ('研究笔记/TSIC_L10_OC64_OC69_OC108_OC110_九因子五日冻结规格_20261008.md', 'E244DD26C07BC252D4BA89DD8C1AB85337FDEFE1BE3347074D479BEF2D61EF6F'),
    'OC113_5d': ('研究笔记/TSIC_L10_OC111_OC114_四因子五日冻结规格_20261010.md', '697E087CC6B939ED87906DA7B3899120C1541FE0602382D8C8B38C0C118A80E7'),
    'OC129_5d': ('研究笔记/TSIC_L10_冲击补给五日诊断与候选冻结_20261014.md', 'B6BAFFE7B51D744410F9C38B9A40499F92944ED0B0F94FC0080ACCB29E94ADAD'),
    'OC159_5d': ('研究笔记/TSIC_L10_OC159_OC161_缓存五日冻结规格_20261021.md', 'C78347620E23C8F776F05B6EE9874F37D40EBAAED10709417CAB649CC4159CE6'),
    'OC129_39d': ('研究笔记/TSIC_L10_OC129_OC130_39日冻结规格_20261014.md', '866AD858F97A567EC49AB4020F85048EC0141EFD18131CBF7F0AD708515BEA53'),
    'OC159_39d': ('研究笔记/TSIC_L10_OC159_39日缓存冻结规格_20261021.md', '66D79DED72112C25DEE6165927FF6C4644B7CB04897524BB0A03A85FD1368E66'),
}


def inspect(root):
    found = {}
    for name, (relative, expected) in SOURCES.items():
        path = root / relative
        if not path.is_file():
            found[name] = {'status': 'HOLD', 'reason': 'MISSING', 'path': relative}
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest().upper()
        found[name] = {'status': 'PASS' if actual == expected else 'HOLD',
                       'path': relative, 'expected_sha256': expected, 'actual_sha256': actual}
    return {'kind': 'read_only_source_identity',
            'status': 'PASS' if all(v['status'] == 'PASS' for v in found.values()) else 'HOLD',
            'sources': found}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = inspect(args.source_root)
    rendered = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding='utf-8')
    print(rendered, end='')
    return 0 if report['status'] == 'PASS' else 2


if __name__ == '__main__':
    sys.exit(main())
