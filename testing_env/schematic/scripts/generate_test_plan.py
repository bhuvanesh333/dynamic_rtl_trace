"""Generate per-case HTML reports from input JSON and latest test results."""
import argparse
from html import escape
import json
from pathlib import Path

from case_catalog import case_files, case_key, find_case, select_cases
from suite_policy import SUITES

BASE = Path(__file__).resolve().parents[1]

def generate(case_file):
    case_file = Path(case_file)
    if case_file.is_dir():
        legacy_file = case_file / f'{case_file.name}.json'
        case_file = legacy_file if legacy_file.is_file() else find_case(
            BASE / 'cases', case_file.name, case_file.parent.name)
    case = json.loads(case_file.read_text(encoding='utf-8'))
    result_file = BASE / 'results' / case_key(case_file) / 'result.json'
    result = json.loads(result_file.read_text(encoding='utf-8')) if result_file.exists() else {}
    actual_file = result_file.with_name('actual.json')
    actual = json.loads(actual_file.read_text(encoding='utf-8')) if actual_file.exists() else []
    snapshots = {item['step']: item for item in actual}
    stale = bool(result_file.exists() and case_file.stat().st_mtime_ns > result_file.stat().st_mtime_ns)
    status = 'STALE' if stale else result.get('status', 'NOT RUN')
    checks = {item['step']: item['status'] for item in result.get('checkpoints', [])}
    rendered = []
    for number, step in enumerate(case['steps'], 1):
        checkpoint = step.get('checkpoint', f'CP{number:02d}')
        status = 'STALE' if stale else checks.get(number, 'NOT RUN')
        values = [checkpoint, ', '.join(step.get('coverage_ids', [])),
                  ' -> '.join(step['inputs']), step.get('description', ''),
                  json.dumps({'current': step.get('expected_state', {}),
                              'cells': step.get('expected_cell_views', {})}), status]
        snapshot = snapshots.get(number)
        if snapshot is None or 'paths' not in snapshot:
            paths_html = '<p>No captured paths available.</p>'
        else:
            current = snapshot.get('graph', {}).get('current', {})
            paths_html = '<p>' + escape(json.dumps(current)) + '</p>' if current else ''
            paths = snapshot['paths']
            paths_html += ('<pre>' + escape('\n'.join(paths)) + '</pre>'
                           if paths else '<p>No reachable paths at this checkpoint.</p>')
        rendered.append('<tr>' + ''.join('<td>' + escape(str(value)) + '</td>' for value in values)
                        + '<td>' + paths_html + '</td></tr>')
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
    html += f'<h1>{escape(case_key(case_file).as_posix())}</h1>'
    html += '<p><strong>Test type:</strong> ' + escape(case.get('test_type', 'unspecified')) + '</p>'
    html += '<p><strong>Suite:</strong> ' + escape(case.get('suite', 'legacy')) + '</p>'
    html += '<p><strong>Coverage:</strong> ' + escape(', '.join(case.get('coverage_ids', []))) + '</p>'
    html += '<p><strong>Case state assertions:</strong> ' + escape(json.dumps({
        'current': case.get('expected_state', {}), 'cells': case.get('expected_cell_views', {})})) + '</p>'
    workspace = case.get('arguments', {}).get('rtl_workspace', '')
    html += '<p><strong>RTL workspace:</strong> <code>' + escape(str(workspace)) + '</code></p>'
    overall = 'STALE' if stale else result.get('status', 'NOT RUN')
    html += '<p><strong>Final comparison:</strong> ' + escape(overall) + '</p><p>Each case uses one CLI session. Each step compares its final graph after all of its inputs.</p>'
    if result.get('error'):
        html += '<p>' + escape(result['error']) + '</p>'
    html += '<p>Complete readable paths below come from the latest captured actual.json, '
    html += 'with the current signal, mode, bits and direction. Each checkpoint shows its own trace; '
    html += 'navigation between checkpoints is not joined into one path.</p>'
    html += '<div class="table-wrap"><table><thead><tr><th>Checkpoint</th><th>Coverage</th><th>Inputs</th><th>Description</th><th>State assertions</th><th>Final comparison</th><th>Complete readable paths (latest capture)</th></tr></thead><tbody>'
    html += ''.join(rendered) + '</tbody></table></div></main>' + '</body></html>'
    report_folder = BASE / 'reports' / case_key(case_file)
    report_folder.mkdir(parents=True, exist_ok=True)
    output = report_folder / 'TEST_PLAN.html'
    output.write_text(html, encoding='utf-8')
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=SUITES)
    parser.add_argument('--test-folder', help='Select an RTL workspace case folder')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--test-id', help='Generate one test plan')
    group.add_argument('--all', action='store_true', help='Generate all test plans (default)')
    args = parser.parse_args(argv)
    try:
        files = select_cases(case_files(BASE / 'cases'), args.test_folder, args.test_id, args.suite, ordered_suites=True)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    if not files:
        parser.error('No matching case JSON files')
    failed = False
    reports = []
    for case_file in files:
        try:
            report = generate(case_file)
            reports.append((case_file, report))
            print(report)
        except (OSError, ValueError, KeyError) as exc:
            print(f'ERROR {case_file.name}: {exc}')
            failed = True
    if not args.test_id:
        rows = []
        for case_file, report in reports:
            case = json.loads(case_file.read_text(encoding='utf-8'))
            result_file = BASE / 'results' / case_key(case_file) / 'result.json'
            result = json.loads(result_file.read_text(encoding='utf-8')) if result_file.exists() else {}
            status = 'NOT RUN'
            if result:
                status = result.get('status', 'NOT RUN')
                if case_file.stat().st_mtime_ns > result_file.stat().st_mtime_ns:
                    status = 'STALE'
            link = report.relative_to(BASE / 'reports').as_posix()
            rows.append('<tr><td><a href="' + escape(link, quote=True) + '">' + escape(case_key(case_file).as_posix()) + '</a></td><td>'
                        + escape(case.get('suite', 'legacy')) + '</td><td>'
                        + escape(', '.join(case.get('coverage_ids', []))) + '</td><td>'
                        + escape(case.get('title', '')) + '</td><td>' + escape(case.get('test_type', 'unspecified')) + '</td><td>' + status + '</td></tr>')
        index = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>All test reports</title>
<style>body{font:16px/1.6 system-ui,sans-serif;background:#f4f6fa;color:#172338;padding:30px}
main{max-width:1200px;margin:auto;background:white;padding:28px;border-radius:12px}
table{width:100%;border-collapse:collapse}th,td{padding:12px;text-align:left;border:1px solid #dce2ec}
th{background:#193b65;color:white}a{color:#185db0}</style></head><body><main>
<h1>All test reports</h1><table><thead><tr><th>Test</th><th>Suite</th><th>Coverage</th><th>Description</th><th>Type</th><th>Status</th></tr></thead><tbody>'''
        index += ''.join(rows) + '</tbody></table></main>' + '</body></html>'
        output = BASE / 'reports' / 'ALL_TEST_REPORTS.html'
        output.write_text(index, encoding='utf-8')
        print(output)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
