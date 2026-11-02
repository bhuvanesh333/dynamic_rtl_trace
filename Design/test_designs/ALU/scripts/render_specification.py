"""Use the packaged DOCX rasterizer with native Word PDF export on Windows.

This host has Word but no LibreOffice. Only the PDF conversion callback is
replaced; page PNG generation still uses the documents skill's render_docx.py.
Run with the bundled document Python, which supplies pdf2image and Pillow.
"""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

BASE = Path(__file__).resolve().parents[1]
SKILL = (Path.home() / '.codex/plugins/cache/openai-primary-runtime/documents/26.1025.11240/skills/documents')
DEPS = Path(sys.executable).parent.parent
poppler = DEPS / 'native/poppler/Library/bin'
os.environ['PATH'] = str(poppler) + os.pathsep + os.environ.get('PATH', '')


def convert_with_word(doc_path, user_profile, output_dir, stem, verbose=False):
    output = Path(output_dir) / (stem + '.pdf')
    cscript = Path(os.environ['SystemRoot']) / 'System32/cscript.exe'
    result = subprocess.run([str(cscript), '//nologo',
                             str(BASE / 'scripts/export_docx_for_qa.vbs'), str(doc_path),
                             str(output)], capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise RuntimeError('Word PDF export failed: ' + result.stderr + result.stdout)
    return str(output), 'Native Word PDF export used because LibreOffice is unavailable.'


if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('packaged_docx_renderer', SKILL / 'render_docx.py')
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    renderer.convert_to_pdf = convert_with_word
    paths = renderer.rasterize(str(BASE / 'docs/ALU_Design_Specification.docx'),
                               str(BASE / 'docs/qa'), dpi=144, verbose=False, emit_pdf=True)
    print(f'Rendered {len(paths)} pages')
    for path in paths:
        print(path)
