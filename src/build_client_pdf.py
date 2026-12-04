"""Build a client PDF from the sealed team report and independently checked metrics."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from contextlib import redirect_stdout

from verify_agent_case import verify
from verify_agent_delivery import main as verify_delivery

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / 'reports'
PDF = ROOT / 'output/pdf/client_report.pdf'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def escape(text):
    chars = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$',
             '#': r'\#', '_': r'\_\allowbreak{}', '{': r'\{', '}': r'\}',
             '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    return ''.join(chars.get(c, c) for c in text)


def prepare():
    with redirect_stdout(io.StringIO()):
        verify_delivery()
    folder = ROOT / 'agent_case'
    paths = {'report': folder / 'client_report.md', 'metrics': folder / 'computed_metrics.json',
             'quality': folder / 'quality_verification.json', 'delivery': folder / 'report_delivery.json',
             'request': folder / 'customer_request.json', 'plan': folder / 'research_plan.json',
             'source': ROOT / 'examples/synthetic_product_input.json',
             'template': REPORTS / 'client_report_template.tex'}
    metrics = json.loads(paths['metrics'].read_bytes())
    verdict = verify(paths['request'].read_bytes(), paths['source'].read_bytes(),
                     paths['plan'].read_bytes(), metrics)
    quality = json.loads(paths['quality'].read_bytes())
    if verdict['status'] != 'PASS' or quality['status'] != 'PASS' or quality['metrics_sha256'] != sha(paths['metrics']):
        raise ValueError('PDF_SOURCE_VERIFICATION_HOLD')
    if metrics['decision'] != 'STOP_AS_INDEPENDENT_CANDIDATE':
        raise ValueError('REPORT_TEMPLATE_DECISION_HOLD')
    paragraphs = paths['report'].read_text().strip().split('\n\n')
    if len(paragraphs) != 6 or not paragraphs[0].startswith('# '):
        raise ValueError('REPORT_STRUCTURE_HOLD: review template mapping')
    refs = metrics['pooled_reference_correlations']
    values = {key: escape(value) for key, value in zip(
        ['LEAD', 'FINDINGS', 'LIMITATIONS', 'DELIVERY', 'OWNER'], paragraphs[1:])}
    values.update({'MEAN_IC': f"{metrics['daily_mean_ic']:.6f}",
                   'LINEAR_RHO': f"{refs['SYN_LINEAR_REFERENCE']['pearson']:.4f}",
                   'SYMMETRIC_RHO': f"{refs['SYN_SYMMETRIC_REFERENCE']['pearson']:.4f}",
                   'POOLED_N': str(refs['SYN_LINEAR_REFERENCE']['n_common']),
                   'THRESHOLD': f"{metrics['dedup_threshold']:.2f}",
                   'DAY_ROWS': '\n'.join(f"{d['date'][-2:]} & {d['pearson']:.6f} & {d['n_common']}\\\\" for d in metrics['daily_ic']),
                   'REPORT_SHA': sha(paths['report'])[:12], 'METRICS_SHA': sha(paths['metrics'])[:12],
                   'QUALITY_SHA': sha(paths['quality'])[:12]})
    text = paths['template'].read_text()
    for key, value in values.items():
        text = text.replace('@@' + key + '@@', value)
    if re.search(r'@@[A-Z_]+@@', text):
        raise ValueError('UNFILLED_TEMPLATE_HOLD')
    tex = REPORTS / 'client_report.tex'
    tex.write_text(text)
    return paths, tex, metrics



def embed_chinese_mapping(compiled):
    # CID-keyed CJK fonts may rely on an external Adobe CMap. Embed that installed
    # TeX resource so extraction also works in readers without built-in CMaps.
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject
    writer = PdfWriter(clone_from=compiled)
    fonts = []
    for page in writer.pages:
        for value in page['/Resources']['/Font'].values():
            font = value.get_object()
            if '/ToUnicode' not in font and '/DescendantFonts' in font:
                info = font['/DescendantFonts'][0].get_object()['/CIDSystemInfo']
                if str(info['/Ordering']) == 'GB1' and str(info['/Registry']) == 'Adobe':
                    fonts.append(font)
    if not fonts:
        return compiled, 0
    lookup = shutil.which('kpsewhich')
    if not lookup and Path('/Library/TeX/texbin/kpsewhich').is_file():
        lookup = '/Library/TeX/texbin/kpsewhich'
    if not lookup:
        raise ValueError('CHINESE_CMAP_LOOKUP_HOLD')
    path = subprocess.check_output([lookup, '--format=cmap', 'Adobe-GB1-UCS2'], text=True).strip()
    if not path:
        raise ValueError('CHINESE_CMAP_MISSING_HOLD')
    stream = DecodedStreamObject()
    stream.set_data(Path(path).read_bytes())
    reference = writer._add_object(stream.flate_encode())
    for font in fonts:
        font[NameObject('/ToUnicode')] = reference
    normalized = compiled.with_name('client_report_unicode.pdf')
    writer.write(normalized)
    return normalized, len(fonts)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--prepare-only', action='store_true', help='Verify sources and generate TeX without compiling.')
    ap.add_argument('--plugin-script', type=Path, help='Path to the LaTeX plugin scripts/compile_latex.py.')
    args = ap.parse_args()
    paths, tex, metrics = prepare()
    if args.prepare_only:
        print('VERIFIED_TEX_READY reports/client_report.tex')
        return
    try:
        from pypdf import PdfReader
    except ImportError:
        raise SystemExit('Install optional PDF dependencies: python3 -m pip install -r requirements-pdf.txt')
    build = REPORTS / 'build'
    build.mkdir(exist_ok=True)
    if args.plugin_script:
        command = [sys.executable, str(args.plugin_script.resolve()), str(tex), '--compiler', 'texlive',
                   '--engine', 'xelatex', '--output-directory', str(build), '--json']
        compiler = 'LaTeX plugin / XeLaTeX'
    else:
        engine = shutil.which('xelatex')
        if not engine and Path('/Library/TeX/texbin/xelatex').is_file():
            engine = '/Library/TeX/texbin/xelatex'
        if not engine:
            raise SystemExit('XeLaTeX is required. Install TeX Live or MacTeX with ctex and Fandol fonts.')
        command = [engine, '-no-shell-escape', '-interaction=nonstopmode', '-halt-on-error',
                   '-output-directory=' + str(build), str(tex)]
        compiler = 'XeLaTeX'
    completed = subprocess.run(command, cwd=REPORTS, capture_output=True, text=True, timeout=120)
    transcript = completed.stdout + completed.stderr
    (build / 'compile_output.txt').write_text(transcript.replace(str(ROOT), '<PROJECT>'))
    if completed.returncode:
        raise SystemExit('LATEX_COMPILE_HOLD: inspect reports/build/compile_output.txt')
    log = (build / 'client_report.log').read_text(errors='replace')
    issues = re.findall(r'(?:Overfull \\[hv]box|Missing character:)[^\n]*', log)
    if issues:
        raise SystemExit('PDF_LAYOUT_HOLD: ' + '; '.join(issues))
    compiled = build / 'client_report.pdf'
    compiled, mapped_fonts = embed_chinese_mapping(compiled)
    reader = PdfReader(compiled)
    content = ''.join(page.extract_text() or '' for page in reader.pages)
    compact = re.sub(r'\s+', '', content)
    required = [f"{metrics['daily_mean_ic']:.6f}", '1.0000', '0.0000', '0.90',
                '合成', '待负责人审阅', 'PENDING_OWNER_REVIEW',
                *[f"{day['pearson']:.6f}" for day in metrics['daily_ic']]]
    if len(reader.pages) != 1 or any(token not in compact for token in required):
        raise ValueError('PDF_CONTENT_OR_PAGE_COUNT_HOLD')
    PDF.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(compiled, PDF)
    receipt = {'status': 'PDF_CONTENT_CHECK_PASS', 'compiler': compiler, 'pages': len(reader.pages),
               'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in paths.values()},
               'tex_sha256': sha(tex), 'pdf_sha256': sha(PDF), 'output': str(PDF.relative_to(ROOT)),
               'required_tokens_checked': required, 'overfull_boxes': 0, 'missing_characters': 0,
               'embedded_chinese_unicode_maps': mapped_fonts,
               'owner_acceptance': 'PENDING_OWNER_REVIEW',
               'visual_review': 'Separate page rendering and human/agent inspection required; not inferred from compilation.'}
    (REPORTS / 'pdf_build_receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({'status': receipt['status'], 'output': receipt['output'], 'pages': len(reader.pages)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
