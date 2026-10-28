"""Generate per-case HTML reports from input JSON and latest test results."""
import argparse
from html import escape
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

COMMENT_SCRIPT = '''<script>
document.querySelectorAll('[data-open-rtl]').forEach(link => {
  link.addEventListener('click', async event => {
    event.preventDefault();
    const status = document.getElementById('rtl-open-status');
    if (location.protocol !== 'http:') {
      status.textContent = 'Open this report through serve_reports.py to open the folder.';
      return;
    }
    try {
      const response = await fetch('/api/open-rtl', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({test_id: link.dataset.openRtl})});
      if (!response.ok) throw new Error(await response.text());
      status.textContent = 'Folder opened in Explorer.';
    } catch (error) { status.textContent = 'Could not open folder: ' + error.message; }
  });
});
document.querySelectorAll('[data-comment-key]').forEach(box => {
  const editor = box.querySelector('textarea');
  const status = box.querySelector('[role="status"]');
  const [testId, checkpoint = 'summary'] = box.dataset.commentKey.split(':');
  if (location.protocol === 'http:') {
    fetch('/cases/' + encodeURIComponent(testId) + '/comments.json', {cache: 'no-store'})
      .then(response => response.ok ? response.json() : {})
      .then(saved => { if (!editor.dataset.edited && Object.hasOwn(saved, checkpoint)) editor.value = saved[checkpoint]; })
      .catch(() => { status.textContent = 'Could not load saved comments'; });
  }
  editor.addEventListener('input', () => { editor.dataset.edited = 'true'; status.textContent = 'Unsaved'; });
  box.querySelector('button').addEventListener('click', async () => {
    if (location.protocol !== 'http:') {
      status.textContent = 'Open through serve_reports.py to save into the project';
      return;
    }
    try {
      const response = await fetch('/api/comments', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({test_id: testId, key: checkpoint, text: editor.value})});
      if (!response.ok) throw new Error('Save failed');
      status.textContent = 'Saved to project folder';
    } catch (error) { status.textContent = 'Save failed; check that the report server is running'; }
  });
});
</script>'''


def comment_editor(key, text):
    test_id, _, checkpoint = key.partition(':')
    comments_file = BASE / 'cases' / test_id / 'comments.json'
    if comments_file.exists():
        comments = json.loads(comments_file.read_text(encoding='utf-8'))
        text = comments.get(checkpoint or 'summary', text)
    return ('<div data-comment-key="' + escape(key, quote=True) + '">'
            '<textarea aria-label="Comments" rows="3" style="min-width:220px;width:100%;box-sizing:border-box">'
            + escape(str(text)) + '</textarea><br><button type="button">Save</button> '
            '<small role="status" aria-live="polite"></small></div>')


def generate(folder):
    case_file = folder / f'{folder.name}.json'
    case = json.loads(case_file.read_text(encoding='utf-8'))
    rows = [{'test': case['test_id'],
             'checkpoint': step.get('checkpoint', f'CP{i:02d}'),
             'what is checked': step.get('description', ''),
             'comments': step.get('comments', '')}
            for i, step in enumerate(case['steps'], 1)]
    result_file = BASE / 'results' / folder.name / 'result.json'
    result = json.loads(result_file.read_text(encoding='utf-8')) if result_file.exists() else {}
    statuses = {entry['step']: entry['status'] for entry in result.get('checkpoints', [])}
    checkpoints = {step.get('checkpoint', f'CP{i:02d}'): (i, step)
                   for i, step in enumerate(case['steps'], 1)}
    stale = bool(result_file.exists() and case_file.stat().st_mtime_ns > result_file.stat().st_mtime_ns)
    rendered = []
    for row in rows:
        if row['test'] != case['test_id']:
            raise ValueError(f"Unexpected test ID in table: {row['test']}")
        checkpoint = row['checkpoint']
        if checkpoint not in checkpoints:
            raise ValueError(f'Unknown checkpoint {checkpoint}')
        number, step = checkpoints[checkpoint]
        status = 'STALE' if stale else statuses.get(number, 'NOT RUN')
        comment = row.get('comments', '') or step.get('comments', '')
        if status == 'FAIL' and result.get('step') == number:
            comment = (comment + ' ' + result.get('error', '')).strip()
        values = [row['test'], checkpoint, row['what is checked'], status]
        rendered.append('<tr>' + ''.join('<td>' + escape(str(value)) + '</td>' for value in values)
                        + '<td>' + comment_editor(case['test_id'] + ':' + checkpoint, comment) + '</td></tr>')
    html = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Test plan</title><style>
body{font:16px/1.6 system-ui,sans-serif;background:#f4f6fa;color:#172338;margin:0;padding:30px}
main{max-width:1200px;margin:auto;background:white;padding:28px;border-radius:12px}
.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse}
th,td{padding:12px;text-align:left;border:1px solid #dce2ec;vertical-align:top;white-space:pre-wrap}
th{background:#193b65;color:white}tr:nth-child(even){background:#f6f8fc}
small{color:#536174}</style></head><body><main>'''
    html += f'<h1>{escape(case["test_id"])}</h1>'
    workspace = case.get('arguments', {}).get('rtl_workspace', '')
    html += ('<p><strong>RTL workspace:</strong> <a href="#" data-open-rtl="'
             + escape(case['test_id'], quote=True) + '"><code>' + escape(str(workspace))
             + '</code></a> <small id="rtl-open-status" role="status" aria-live="polite"></small></p>')
    html += '<div class="table-wrap"><table><thead><tr><th>Test</th><th>Checkpoint</th><th>What is checked</th><th>Status</th><th>Comments</th></tr></thead><tbody>'
    html += ''.join(rendered) + '</tbody></table></div></main>' + COMMENT_SCRIPT + '</body></html>'
    report_folder = BASE / 'reports' / folder.name
    report_folder.mkdir(parents=True, exist_ok=True)
    output = report_folder / 'TEST_PLAN.html'
    output.write_text(html, encoding='utf-8')
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--test-id', help='Generate one test plan')
    group.add_argument('--all', action='store_true', help='Generate all test plans (default)')
    args = parser.parse_args(argv)
    folders = sorted(path.parent for path in (BASE / 'cases').glob('TC*/*.json')
                     if path.stem == path.parent.name)
    if args.test_id:
        folders = [folder for folder in folders if folder.name == args.test_id]
    if not folders:
        parser.error('No matching case JSON files')
    failed = False
    reports = []
    for folder in folders:
        try:
            report = generate(folder)
            reports.append(report)
            print(report)
        except (OSError, ValueError, KeyError) as exc:
            print(f'ERROR {folder.name}: {exc}')
            failed = True
    if not args.test_id:
        rows = []
        for report in reports:
            folder = BASE / 'cases' / report.parent.name
            case_file = folder / f'{folder.name}.json'
            case = json.loads(case_file.read_text(encoding='utf-8'))
            result_file = BASE / 'results' / folder.name / 'result.json'
            result = json.loads(result_file.read_text(encoding='utf-8')) if result_file.exists() else {}
            checks = [entry['status'] for entry in result.get('checkpoints', [])]
            status = 'NOT RUN'
            if result:
                status = 'FAIL' if not result.get('passed') else 'RECORDED' if 'RECORDED' in checks else 'PASS'
                if case_file.stat().st_mtime_ns > result_file.stat().st_mtime_ns:
                    status = 'STALE'
            link = report.relative_to(BASE / 'reports').as_posix()
            rows.append('<tr><td><a href="' + escape(link, quote=True) + '">' + escape(case['test_id']) + '</a></td><td>'
                        + escape(case.get('title', '')) + '</td><td>' + status + '</td><td>'
                        + comment_editor(case['test_id'], result.get('error', '')) + '</td></tr>')
        index = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>All test reports</title>
<style>body{font:16px/1.6 system-ui,sans-serif;background:#f4f6fa;color:#172338;padding:30px}
main{max-width:1200px;margin:auto;background:white;padding:28px;border-radius:12px}
table{width:100%;border-collapse:collapse}th,td{padding:12px;text-align:left;border:1px solid #dce2ec}
th{background:#193b65;color:white}a{color:#185db0}</style></head><body><main>
<h1>All test reports</h1><table><thead><tr><th>Test</th><th>Description</th><th>Status</th><th>Comments</th></tr></thead><tbody>'''
        index += ''.join(rows) + '</tbody></table></main>' + COMMENT_SCRIPT + '</body></html>'
        output = BASE / 'reports' / 'ALL_TEST_REPORTS.html'
        output.write_text(index, encoding='utf-8')
        print(output)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
