"""Generate RTL query reports with input/output source lines and next selectors."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import re
import os

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
SOURCE_DIR = BASE / 'reports' / 'focused_run' / 'source'
HEADERS = ('Checkpoint', 'Direction', 'Input source', 'Output source',
           'Next trace', 'Description', 'Final comparison')
STYLE = '''<style>
body{font:14px/1.5 system-ui,sans-serif;background:#f4f6fa;color:#172338;margin:0;padding:24px}
main{max-width:1800px;margin:auto;background:white;padding:24px;border-radius:10px}
.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;margin:14px 0 28px}
th,td{padding:10px;text-align:left;border:1px solid #dce2ec;vertical-align:top}
th{background:#193b65;color:white}tr:nth-child(even){background:#f6f8fc}
a{color:#155caf}code{overflow-wrap:anywhere;font-size:12px}
.rtl{display:block;white-space:pre-wrap;tab-size:4;margin:5px 0}
.source{min-width:245px}.output{min-width:300px}.record+.record{border-top:1px solid #dce2ec;margin-top:12px;padding-top:10px}
mark{background:#ffe69a}small{color:#536174}.issue{background:#fff1dc;padding:12px}
h2{margin-top:32px}details{margin:10px 0}summary{cursor:pointer}
</style>'''
SOURCE_CACHE = {}
SOURCE_COLUMNS = {}
SOURCE_HASHES = {}


def read_json(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def relative(path, destination):
    return Path(os.path.relpath(path, destination.parent)).as_posix()


def anchor(path, label, destination):
    return '<a href="' + escape(relative(path, destination), quote=True) + '">' + escape(label) + '</a>'


def source_data(location):
    if not isinstance(location, str):
        return None
    try:
        filename, line, column = location.rsplit(':', 2)
        line, column = int(line), int(column)
    except ValueError:
        return None
    path = Path(filename.replace('\\', '/'))
    path = (ROOT / path).resolve() if not path.is_absolute() else path.resolve()
    if not path.is_file():
        return None
    if path not in SOURCE_CACHE:
        SOURCE_CACHE[path] = (path.read_text(encoding='utf-8').splitlines(), hashlib.sha256(path.read_bytes()).hexdigest())
    lines, digest = SOURCE_CACHE[path]
    if line < 1 or line > len(lines) or column < 1 or column > len(lines[line - 1]) + 1:
        return None
    try:
        filename = path.relative_to(ROOT).as_posix()
    except ValueError:
        filename = path.as_posix()
    expected = SOURCE_HASHES.get(filename)
    stale = expected is not None and expected != digest
    text = lines[line - 1]
    match = re.match(r'[A-Za-z_$][A-Za-z0-9_$]*', text[column - 1:])
    token = match.group() if match else text[column - 1:column]
    viewer = SOURCE_DIR / (path.stem + '_' + hashlib.sha256(filename.encode()).hexdigest()[:10] + '.html')
    SOURCE_COLUMNS.setdefault(path, {}).setdefault(line, set()).add(column)
    return dict(path=path, file=filename, line=line, column=column, text=text,
                token=token, viewer=viewer, stale=stale)


def source_html(location, label, destination):
    source = source_data(location)
    if source is None:
        return '<div><strong>' + escape(label) + ':</strong> ' + escape(location or 'Location not reported') + '</div>'
    text = f'{source["file"]}:{source["line"]}:{source["column"]}'
    if source['stale']:
        return '<div class="issue">' + escape(label + ': ' + text) + '<br>Source changed since capture; RTL snippet withheld.</div>'
    start = source['column'] - 1
    end = start + len(source['token'])
    snippet = escape(source['text'][:start]) + '<mark>' + escape(source['text'][start:end]) + '</mark>' + escape(source['text'][end:])
    href = relative(source['viewer'], destination) + '#L' + str(source['line'])
    return ('<div><strong>' + escape(label) + ':</strong> <a href="' + escape(href, quote=True) + '">' + escape(text)
            + '</a><code class="rtl">' + snippet + '</code><small>Line ' + str(source['line'])
            + ', column ' + str(source['column']) + '</small></div>')


def selection_location(step):
    select = step['select']
    return f'{select["file"]}:{select["line"]}:{select["column"]}'


def load_case(folder):
    path = folder / (folder.name + '.json')
    case = read_json(path)
    results = BASE / 'results' / case['test_id']
    result = read_json(results / 'result.json', {})
    workflow = read_json(results / 'workflow_result.json', {})
    review = read_json(results / 'review.json', {})
    snapshots = {item['step']: item['report'] for item in read_json(results / 'actual.json', [])}
    checks = {item['step']: item['status'] for item in result.get('checkpoints', [])}
    stale = ((results / 'result.json').exists() and path.stat().st_mtime_ns > (results / 'result.json').stat().st_mtime_ns)
    if review.get('case_sha256'):
        stale = stale or review['case_sha256'] != hashlib.sha256(path.read_bytes()).hexdigest()
    raw_status = result.get('status', 'NOT_RUN')
    status = 'BLOCKED' if raw_status == 'RECORDED' and workflow.get('status') == 'BLOCKED' else raw_status
    for step in case['steps']:
        src = source_data(selection_location(step))
        stale = stale or bool(src and src['stale'])
    if stale:
        status = 'STALE'
    return dict(case=case, path=path, results=results, result=result, workflow=workflow,
                snapshots=snapshots, checks=checks, status=status)


def input_html(step, report, destination):
    names = [match['signal'] for match in (report or {}).get('matches', [])]
    if not names and step.get('expected_signal'):
        names = [step['expected_signal'] + ' (planned)']
    return ('<br>'.join('<code>' + escape(name) + '</code>' for name in names)
            + source_html(selection_location(step), 'Query source', destination)
            + ('<small>Module: ' + escape(step['select']['module']) + '</small>' if step['select'].get('module') else ''))


def output_html(report, destination):
    if report is None:
        return 'NOT_RUN'
    if not report.get('matches'):
        return 'No selected signal matched the query.'
    records = []
    for match in report['matches']:
        if not match['dependencies']:
            records.append('<div class="record"><code>' + escape(match['signal']) + '</code><br>No output records reported at this occurrence.</div>')
        for dep in match['dependencies']:
            kind = 'Dependency endpoint' if dep.get('via_kind') else 'Use of the selected signal'
            text = '<div class="record"><strong>' + kind + '</strong><br><code>' + escape(dep['signal']) + '</code><br><small>Role: ' + escape(dep['role']) + '</small>'
            if 'next_source' in dep:
                text += source_html(dep['next_source'], 'Suggested next query source', destination)
                if dep.get('next_module'):
                    text += '<small>Next module: ' + escape(dep['next_module']) + '</small>'
            text += source_html(dep.get('declared'), 'Declared at', destination)
            for used in dep.get('used', []):
                text += source_html(used, 'Used at', destination)
            if dep.get('via'):
                text += source_html(dep['via'], 'Via ' + dep.get('via_kind', 'assignment'), destination)
            records.append(text + '</div>')
    return ''.join(records)


def next_html(data, number, destination):
    case = data['case']
    previous = data['snapshots'].get(number)
    rendered = []
    for index, step in enumerate(case['steps'], 1):
        follow = step.get('follow_from')
        if not follow or follow['step'] != number or index not in data['snapshots'] or previous is None:
            continue
        candidates = [dep for match in previous['matches']
                      if match['signal'] == (follow.get('source') or follow['signal'])
                      for dep in match['dependencies'] if dep['signal'] == follow['signal']]
        present = any(follow['location'] in dep.get('used', []) if follow['kind'] == 'use'
                      else dep.get('declared') == follow['location'] and dep.get('via') == follow.get('via')
                      for dep in candidates)
        reached = any(match['signal'] == follow['signal'] for match in data['snapshots'][index]['matches'])
        if not present or not reached:
            rendered.append('<div class="issue">Next-query evidence does not match the captured endpoint.</div>')
            continue
        rendered.append('<div class="record"><a href="#' + case['test_id'] + '-' + step['checkpoint'] + '">' + step['checkpoint']
                        + '</a>: <code>' + escape(follow['signal']) + '</code><br><small>'
                        + escape(follow['kind'] + ' lookup; ' + step['direction']) + '</small>'
                        + source_html(selection_location(step), 'Executed next selector', destination) + '</div>')
    return ''.join(rendered) or 'No further dependency/use query executed from this checkpoint.'


def checkpoint_status(data, number):
    if data['status'] == 'STALE':
        return 'STALE'
    if number not in data['snapshots']:
        return 'NOT_RUN'
    if data['status'] == 'BLOCKED':
        return 'BLOCKED'
    return data['checks'].get(number, 'NOT_RUN')


def case_section(data, destination):
    case = data['case']
    text = '<section><h2 id="' + escape(case['test_id'], quote=True) + '">' + escape(case['test_id'] + ' ' + case.get('title', '')) + '</h2>'
    text += '<p><strong>Final comparison:</strong> ' + escape(data['status']) + '</p>'
    if case.get('description'):
        text += '<p>' + escape(case['description']) + '</p>'
    resources = [(data['path'], 'Case'), (data['results'] / 'actual.json', 'Captured output'),
                 (data['results'] / 'console.log', 'Commands and console'), (data['results'] / 'review.json', 'Review evidence')]
    text += '<p>' + ' · '.join(anchor(path, name, destination) for path, name in resources if path.exists()) + '</p>'
    if data['status'] == 'BLOCKED':
        issues = sorted({issue['message'] for issue in data['workflow'].get('issues', [])})
        text += '<p class="issue">' + escape(data['workflow'].get('reason', 'Analysis incomplete.')) + (' ' + escape('; '.join(issues)) if issues else '') + '</p>'
    elif data['result'].get('error'):
        text += '<p class="issue">' + escape(data['result']['error']) + '</p>'
    text += '<div class="table-wrap"><table><thead><tr>' + ''.join('<th>' + h + '</th>' for h in HEADERS) + '</tr></thead><tbody>'
    for number, step in enumerate(case['steps'], 1):
        report = data['snapshots'].get(number)
        values = [escape(step.get('checkpoint', f'CP{number:02d}')), escape(step['direction']),
                  input_html(step, report, destination), output_html(report, destination), next_html(data, number, destination),
                  escape(step.get('description', '')), escape(checkpoint_status(data, number))]
        text += '<tr id="' + case['test_id'] + '-' + step.get('checkpoint', f'CP{number:02d}') + '">' + ''.join('<td' + (' class="source"' if i in (2, 4) else ' class="output"' if i == 3 else '') + '>' + value + '</td>' for i, value in enumerate(values)) + '</tr>'
    text += '</tbody></table></div>'
    if case.get('stop_reason'):
        text += '<p><strong>Chain end:</strong> ' + escape(case['stop_reason']) + '</p>'
    return text + '</section>'


def document(title, body):
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + escape(title) + '</title>' + STYLE + '</head><body><main><h1>' + escape(title) + '</h1>' + body + '</main></body></html>'


def generate(folder, write_sources=True):
    if not SOURCE_HASHES:
        plan = read_json(BASE / 'reports' / 'focused_run' / 'plan.json', [])
        SOURCE_HASHES.update({filename: digest for w in plan for filename, digest in w.get('source_sha256', {}).items()})
    data = load_case(folder)
    destination = BASE / 'reports' / folder.name / 'TEST_PLAN.html'
    destination.parent.mkdir(parents=True, exist_ok=True)
    note = '<p>Input source is the selected query location. Output source lists every returned driver/load or use, with declaration, use and linking statement lines. Next trace lists selectors actually executed. A backward query returns drivers; a forward declaration query can return uses of the same signal.</p>'
    destination.write_text(document(folder.name + ' RTL source trace', note + case_section(data, destination)), encoding='utf-8')
    if write_sources:
        write_source_pages()
    return destination


def write_source_pages():
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    for path, (lines, digest) in SOURCE_CACHE.items():
        try:
            filename = path.relative_to(ROOT).as_posix()
        except ValueError:
            filename = path.as_posix()
        viewer = SOURCE_DIR / (path.stem + '_' + hashlib.sha256(filename.encode()).hexdigest()[:10] + '.html')
        rows = []
        for number, line in enumerate(lines, 1):
            last = 0
            parts = []
            for column in sorted(SOURCE_COLUMNS.get(path, {}).get(number, [])):
                start = column - 1
                if start < last:
                    continue
                match = re.match(r'[A-Za-z_$][A-Za-z0-9_$]*', line[start:])
                end = min(len(line), start + (len(match.group()) if match else 1))
                parts += [escape(line[last:start]), '<mark>' + escape(line[start:end]) + '</mark>']
                last = end
            parts.append(escape(line[last:]))
            rows.append('<tr id="L' + str(number) + '"><td>' + str(number) + '</td><td><code class="rtl">' + ''.join(parts) + '</code></td></tr>')
        body = '<p>SHA-256: <code>' + digest + '</code></p><table>' + ''.join(rows) + '</table>'
        viewer.write_text(document(filename, body), encoding='utf-8')


def write_index(data_items, destination):
    rows = []
    for data in data_items:
        case = data['case']
        case_report = BASE / 'reports' / case['test_id'] / 'TEST_PLAN.html'
        rows.append('<tr><td>' + anchor(case_report, case['test_id'], destination) + '</td><td>' + escape(case.get('title', '')) + '</td><td>' + escape(case.get('workspace_id', case.get('arguments', {}).get('rtl_workspace', ''))) + '</td><td>' + escape(data['status']) + '</td></tr>')
    counts = {status: sum(data['status'] == status for data in data_items) for status in sorted({d['status'] for d in data_items})}
    summary = '; '.join(str(count) + ' ' + status for status, count in counts.items())
    body = '<p>' + str(len(data_items)) + ' cases; ' + escape(summary) + '. Reports regenerated from saved captures.</p><table><thead><tr><th>Test</th><th>Description</th><th>Workspace</th><th>Final comparison</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table>'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(document('RTL trace reports with input and output sources', body), encoding='utf-8')


def md_code(value):
    return '`' + str(value).replace('|', '\\|').replace('`', '&#96;').replace('\n', ' ') + '`'


def source_md(location, label):
    source = source_data(location)
    if source is None:
        return label + ': ' + md_code(location or 'Location not reported')
    text = f'{source["file"]}:{source["line"]}:{source["column"]}'
    target = str(source['path']) + ':' + str(source['line'])
    if source['stale']:
        return label + ': ' + md_code(text) + '<br>Source changed since capture; RTL snippet withheld.'
    return label + ': [' + text.replace('|', '\\|') + '](' + target + ')<br>' + md_code(source['text'].strip())


def markdown_section(data):
    case = data['case']
    lines = ['## ' + case['test_id'] + ' ' + case.get('title', ''), '',
             'Final comparison: **' + data['status'] + '**', '',
             '| ' + ' | '.join(HEADERS) + ' |', '| ' + ' | '.join(['---'] * len(HEADERS)) + ' |']
    for number, step in enumerate(case['steps'], 1):
        report = data['snapshots'].get(number)
        names = [match['signal'] for match in (report or {}).get('matches', [])]
        inp = '<br>'.join(md_code(name) for name in names) + '<br>' + source_md(selection_location(step), 'Query source')
        outputs = []
        for match in (report or {}).get('matches', []):
            if not match['dependencies']:
                outputs.append(md_code(match['signal']) + '<br>No output records reported at this occurrence.')
            for dep in match['dependencies']:
                record = [md_code(dep['signal']) + ' (' + dep['role'] + ')', source_md(dep.get('declared'), 'Declared at')]
                if 'next_source' in dep:
                    record.insert(1, source_md(dep['next_source'], 'Suggested next query source'))
                record.extend(source_md(used, 'Used at') for used in dep.get('used', []))
                if dep.get('via'):
                    record.append(source_md(dep['via'], 'Via ' + dep.get('via_kind', 'assignment')))
                outputs.append('<br>'.join(record))
        next_steps = []
        for index, nxt in enumerate(case['steps'], 1):
            follow = nxt.get('follow_from')
            if follow and follow['step'] == number and index in data['snapshots']:
                next_steps.append(nxt['checkpoint'] + ': ' + md_code(follow['signal']) + '<br>' + source_md(selection_location(nxt), 'Executed next selector'))
        values = [step.get('checkpoint', f'CP{number:02d}'), step['direction'], inp,
                  '<br>'.join(outputs) or 'NOT_RUN', '<br>'.join(next_steps) or 'No further dependency/use query executed.',
                  step.get('description', '').replace('|', '\\|').replace('\n', ' '), checkpoint_status(data, number)]
        lines.append('| ' + ' | '.join(values) + ' |')
    return lines + ['']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--test-id')
    group.add_argument('--all', action='store_true')
    args = parser.parse_args(argv)
    folders = sorted(p.parent for p in (BASE / 'cases').glob('RT*/*.json') if p.stem == p.parent.name and (not args.test_id or p.stem == args.test_id))
    if not folders:
        parser.error('No matching case JSON files')
    focused = BASE / 'reports' / 'focused_run'
    plan = read_json(focused / 'plan.json', [])
    SOURCE_HASHES.update({filename: digest for w in plan for filename, digest in w.get('source_sha256', {}).items()})
    data_items = []
    failed = False
    for folder in folders:
        try:
            print(generate(folder, write_sources=False))
            data_items.append(load_case(folder))
        except (OSError, ValueError, KeyError) as error:
            print(f'ERROR {folder.name}: {error}')
            failed = True
    if not args.test_id:
        write_index(data_items, BASE / 'reports' / 'ALL_TEST_REPORTS.html')
        write_index(data_items, BASE / 'reports' / 'index.html')
        write_index(data_items, focused / 'index.html')
        by_workspace = {}
        for data in data_items:
            by_workspace.setdefault(data['case'].get('workspace_id'), []).append(data)
        for workspace, items in by_workspace.items():
            if workspace:
                destination = focused / (workspace + '.html')
                destination.write_text(document(workspace + ' RTL input and output sources', ''.join(case_section(d, destination) for d in items)), encoding='utf-8')
                markdown = ['# ' + workspace + ' RTL input and output sources', '']
                for data in items:
                    markdown.extend(markdown_section(data))
                (focused / (workspace + '.md')).write_text('\n'.join(markdown) + '\n', encoding='utf-8')
        summary = ['# RTL input and output source reports', '',
                   '| Case | Description | Final comparison | Report |', '| --- | --- | --- | --- |']
        for data in data_items:
            case = data['case']
            summary.append('| ' + case['test_id'] + ' | ' + case.get('title', '').replace('|', '\\|') + ' | ' + data['status']
                           + ' | [' + case['test_id'] + '](../' + case['test_id'] + '/TEST_PLAN.html) |')
        (focused / 'SUMMARY.md').write_text('\n'.join(summary) + '\n', encoding='utf-8')
    write_source_pages()
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
