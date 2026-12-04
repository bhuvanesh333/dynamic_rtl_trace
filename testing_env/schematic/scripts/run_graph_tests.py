"""Replay path CLI sessions and capture readable paths plus trace graphs."""
import argparse
import codecs
import difflib
import hashlib
import io
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time

from case_catalog import case_files, case_id, case_key, select_cases
from suite_policy import SUITES, validate_metadata, validate_cell_views, validate_suite_prompt, validate_checkpoint, validate_alias_paths
from capture_cli import SNAPSHOT_MARKER
from trace_snapshot import SNAPSHOT_FORMAT_VERSION, path_text, require_trace_format, trace_snapshot, validate_navigation

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
CASES = BASE / 'cases'
RESULTS = BASE / 'results'
CAPTURE_CLI = Path(__file__).with_name('capture_cli.py')


def update_html_report():
    """Refresh the test-plan section of the existing HTML guide."""
    rows = []
    for file in case_files(CASES):
        case = json.loads(file.read_text(encoding='utf-8'))
        result_file = RESULTS / case_key(file) / 'result.json'
        result = json.loads(result_file.read_text(encoding='utf-8')) if result_file.exists() else {}
        values = [case_key(file).as_posix(), case.get('suite', 'legacy'), case.get('test_type', 'unspecified'), case.get('title', ''),
                  ' | '.join(' -> '.join(step['inputs']) for step in case['steps']),
                  result.get('status', 'NOT RUN'), result.get('completed_at', '')]
        rows.append('<tr>' + ''.join('<td>' + escape(str(v)) + '</td>' for v in values) + '</tr>')
    section = '''<!-- TEST_PLAN_START -->
<section><h2>Graph test plan and status</h2>
<p>Each test describes one workflow. Each categorized case uses one session with a fixed suite or a dedicated transition scenario. Each step compares only its final graph.</p>
<p>PASS means the graph matched the approved expectation. RECORDED means captured for review; it does not verify correctness. NOT RUN means no checkpoint result is available. Status is refreshed by the runner; reload this page after a run.</p>
<div class="table-wrap"><table><thead><tr><th>Test</th><th>Suite</th><th>Type</th><th>Purpose</th><th>Inputs</th><th>Final comparison</th><th>Run time (IST)</th></tr></thead><tbody>'''
    section += ''.join(rows) + '</tbody></table></div></section>\n<!-- TEST_PLAN_END -->'
    page = ROOT / 'main_usage.html'
    if page.exists():
        text = page.read_text(encoding='utf-8')
        start = text.find('<!-- TEST_PLAN_START -->')
        end = text.find('<!-- TEST_PLAN_END -->')
        if start >= 0 and end >= start:
            text = text[:start] + section + text[end + len('<!-- TEST_PLAN_END -->'):]
        else:
            text = text.replace('</main>', section + '\n</main>')
        page.write_text(text, encoding='utf-8')


def expected_path(file, step, number):
    path = (Path(file).parent / step.get('expected_file',
            f'expected/{case_id(file)}_step{number}.json')).resolve()
    if BASE not in path.parents:
        raise ValueError('Expected files must stay inside testing_env')
    return path


def approve_case(file):
    file = Path(file)
    case = json.loads(file.read_text(encoding='utf-8'))
    validate_metadata(case)
    candidate = json.loads((RESULTS / case_key(file) / 'candidate_expected.json').read_text(encoding='utf-8'))
    if candidate.get('test_folder') != file.parent.name or candidate.get('test_id') != case_id(file):
        raise ValueError('Candidate belongs to a different folder or case; record again')
    if candidate.get('snapshot_format_version') != SNAPSHOT_FORMAT_VERSION:
        raise ValueError('Candidate format changed; record and review trace-only snapshots before approval')
    if candidate['case_sha256'] != hashlib.sha256(file.read_bytes()).hexdigest():
        raise ValueError('Case changed since recording; record it again before approval')
    if [item['step'] for item in candidate['graphs']] != list(range(1, len(case['steps']) + 1)):
        raise ValueError('Candidate must contain exactly one graph per case step, in order')
    for item in candidate['graphs']:
        graph = item['graph']
        require_trace_format(graph)
        validate_alias_paths(graph)
        if 'cell_views' in item:
            validate_checkpoint(case, case['steps'][item['step'] - 1], graph, item['cell_views'])
        elif case.get('suite') or any(key in owner for owner in (case, case['steps'][item['step'] - 1])
                                    for key in ('expected_state', 'expected_cell_views')):
            raise ValueError('Categorized candidates require cell_views; record again')
        if trace_snapshot(graph) != graph:
            raise ValueError('Candidate must contain only current trace nodes, cells and edges')
        if item.get('paths') != path_text(graph):
            raise ValueError('Candidate paths must match its trace graph; record and review again')
    for item in candidate['graphs']:
        number = item['step']
        path = expected_path(file, case['steps'][number - 1], number)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(item, indent=2), encoding='utf-8')
    return {'test_folder': file.parent.name, 'test_id': case['test_id'], 'passed': True}


def compare(actual, expected, path='graph'):
    """Compare specified fields; arrays must match exactly in order and length."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key, value in expected.items():
            if key not in actual:
                raise AssertionError(f'{path}: missing {key}')
            compare(actual[key], value, f'{path}.{key}')
    elif isinstance(expected, list) and isinstance(actual, list):
        if len(actual) != len(expected):
            raise AssertionError(f'{path}: expected {len(expected)} entries, got {len(actual)}')
        for index, (a, e) in enumerate(zip(actual, expected)):
            compare(a, e, f'{path}[{index}]')
    elif type(actual) is not type(expected) or actual != expected:
        raise AssertionError(f'{path}: expected {expected!r}, got {actual!r}')


def run_case(file, record=False):
    file = Path(file)
    case = json.loads(Path(file).read_text(encoding='utf-8'))
    validate_metadata(case)
    name = case['test_id']
    if not name or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in name):
        raise ValueError('Invalid test_id')
    if case_id(file) != name:
        raise ValueError('Case filename ID must match test_id')
    steps = case.get('steps')
    if not isinstance(steps, list) or not steps:
        raise ValueError('steps must be a nonempty list')
    for step in steps:
        inputs = step.get('inputs') if isinstance(step, dict) else None
        if not isinstance(inputs, list) or not inputs or any(
                not isinstance(cmd, str) or not cmd.strip() or '\n' in cmd or '\r' in cmd
                for cmd in inputs):
            raise ValueError('Each step.inputs must be a nonempty list of single-line command strings')
    commands = [cmd for step in steps for cmd in step['inputs']]
    if commands[-1].strip().lower() != 'q':
        raise ValueError('The final input must be q to exit cleanly')
    for index, step in enumerate(steps):
        for pos, cmd in enumerate(step['inputs']):
            if cmd.strip().lower() == 'q' and (
                    pos != len(step['inputs']) - 1 or
                    (index < len(steps) - 1 and 'arguments' not in steps[index + 1])):
                raise ValueError('q must end a session; the next step needs arguments to start a new session')
        if index and 'arguments' in step and steps[index - 1]['inputs'][-1].strip().lower() != 'q':
            raise ValueError('End the previous session with q before a step with arguments')
    paths = [expected_path(file, step, i) for i, step in enumerate(steps, 1)]
    if len(set(paths)) != len(paths):
        raise ValueError('Each step must have a distinct expected_file')
    arguments = {**case['arguments'], **steps[0].get('arguments', {})}
    enabled = arguments.pop('yosys', False)
    if not isinstance(enabled, bool):
        raise ValueError('yosys must be a boolean')
    command = [sys.executable, '-u', str(CAPTURE_CLI), str(ROOT / 'main.py'), '--rerun-schematic' if enabled else '--no-rerun-schematic', '--no-ast', '--schematic']
    for key, value in arguments.items():
        command += ['--output-dir' if key == 'yosys_output' else '--' + key.replace('_', '-'), 'None' if value is None else str(value)]
    timeout = float(case.get('timeout_seconds', 30))
    if timeout <= 0:
        raise ValueError('timeout_seconds must be positive')
    folder = RESULTS / case_key(file)
    folder.mkdir(parents=True, exist_ok=True)
    if record:
        (folder / 'candidate_expected.json').unlink(missing_ok=True)
    result = {'test_folder': file.parent.name, 'test_id': name, 'snapshot_format_version': SNAPSHOT_FORMAT_VERSION, 'passed': False, 'command': command, 'inputs': [], 'checkpoints': [], 'status': 'FAIL', 'sessions': [command]}
    result['suite'] = case.get('suite', 'legacy')
    result['coverage_ids'] = case.get('coverage_ids', [])
    graph = None
    cell_views = []
    snapshots, expectations = [], []
    transcript = []
    events = queue.Queue()
    def launch(command):
        return subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding='utf-8', errors='replace',
            env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})

    process = launch(command)

    def read():
        # Chunked pipe reads keep multi-megabyte graph snapshots practical.
        # read1 returns available bytes without waiting to fill the buffer;
        # an incremental decoder handles UTF-8 split across chunk boundaries.
        decoder = io.IncrementalNewlineDecoder(
            codecs.getincrementaldecoder('utf-8')(errors='replace'), translate=True)
        try:
            while True:
                chunk = process.stdout.buffer.read1(65536)
                if not chunk:
                    break
                text = decoder.decode(chunk)
                if text:
                    events.put(text)
            tail = decoder.decode(b'', final=True)
            if tail:
                events.put(tail)
        finally:
            events.put(None)

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    def wait_for_graph(prompt):
        nonlocal cell_views
        if not isinstance(prompt, str) or not prompt:
            raise ValueError('wait_for must be nonempty text')
        segment = ''
        deadline = time.monotonic() + timeout
        while not segment.endswith(prompt):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AssertionError(f'Timeout waiting for {prompt!r}')
            try:
                char = events.get(timeout=remaining)
            except queue.Empty:
                raise AssertionError(f'Timeout waiting for {prompt!r}') from None
            if char is None:
                raise AssertionError(f'Process exited before {prompt!r}')
            transcript.append(char)
            segment += char
        start = segment.rfind(SNAPSHOT_MARKER)
        if start < 0:
            raise AssertionError('No test snapshot found before prompt')
        snapshot = json.JSONDecoder().raw_decode(segment[start + len(SNAPSHOT_MARKER):])[0]
        displayed_paths = snapshot.pop('path_text', None)
        cell_views = snapshot.pop('cell_views')
        validate_cell_views(cell_views)
        # Rebuild from this prompt's current routes only. No previous checkpoint
        # nodes, edges or path prefixes can enter the next checkpoint.
        snapshot = trace_snapshot(snapshot)
        if displayed_paths != path_text(snapshot):
            raise AssertionError('Displayed CLI paths do not match the captured trace graph')
        validate_suite_prompt(case, snapshot, cell_views)
        return snapshot

    try:
        graph = wait_for_graph(case.get('wait_for', 'q quit: '))
        for number, step in enumerate(steps, 1):
            result['step'] = number
            checkpoint = {'step': number, 'checkpoint': step.get('checkpoint', f'CP{number:02d}'),
                          'coverage_ids': step.get('coverage_ids', []), 'status': 'FAIL'}
            result['checkpoints'].append(checkpoint)
            if number > 1 and 'arguments' in step:
                reader.join(timeout=5)
                while not events.empty():
                    char = events.get_nowait()
                    if char is not None:
                        transcript.append(char)
                process.stdout.close()
                arguments = {**case['arguments'], **step['arguments']}
                enabled = arguments.pop('yosys', False)
                if not isinstance(enabled, bool):
                    raise ValueError('yosys must be a boolean')
                command = [sys.executable, '-u', str(CAPTURE_CLI), str(ROOT / 'main.py'), '--rerun-schematic' if enabled else '--no-rerun-schematic', '--no-ast', '--schematic']
                for key, value in arguments.items():
                    command += ['--output-dir' if key == 'yosys_output' else '--' + key.replace('_', '-'), 'None' if value is None else str(value)]
                result['sessions'].append(command)
                process = launch(command)
                reader = threading.Thread(target=read, daemon=True)
                reader.start()
                graph = wait_for_graph(step.get('wait_for', case.get('wait_for', 'q quit: ')))
            for cmd in step['inputs']:
                entry = {'step': number, 'input': cmd, 'status': 'FAIL'}
                result['inputs'].append(entry)
                process.stdin.write(cmd + '\n')
                process.stdin.flush()
                if cmd.strip().lower() == 'q':
                    process.stdin.close()
                    process.wait(timeout=timeout)
                    expected_exit = case.get('expected_exit_code', 0)
                    if process.returncode != expected_exit:
                        raise AssertionError(f'Expected exit {expected_exit}, got {process.returncode}')
                else:
                    next_graph = wait_for_graph(step.get('wait_for', case.get('wait_for', 'q quit: ')))
                    validate_navigation(graph, next_graph, cmd)
                    graph = next_graph
                entry['status'] = 'SENT'
            snapshot = trace_snapshot(graph, endpoint=step.get('trace_endpoint'))
            validate_checkpoint(case, step, snapshot, cell_views)
            snapshots.append({'step': number, 'paths': path_text(snapshot), 'graph': snapshot,
                              'cell_views': cell_views})
            if not record:
                expected = json.loads(expected_path(file, step, number).read_text(encoding='utf-8'))
                if not isinstance(expected.get('graph'), dict) or not isinstance(expected.get('paths'), list):
                    raise ValueError('Expected checkpoint needs readable paths and graph; record, review and approve again')
                if case.get('suite') and 'cell_views' not in expected:
                    raise ValueError('Categorized baselines require cell_views; record, review and approve again')
                require_trace_format(expected['graph'])
                expectations.append(expected)
                compare(snapshots[-1], expected, f'step[{number}]')
            checkpoint['status'] = 'RECORDED' if record else 'PASS'
        result['passed'] = True
        result['status'] = 'RECORDED' if record else 'PASS'
    except Exception as exc:
        result['error'] = str(exc)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        reader.join(timeout=5)
        while not events.empty():
            char = events.get_nowait()
            if char is not None:
                transcript.append(char)
        if not process.stdin.closed:
            process.stdin.close()
        process.stdout.close()
        for number in range(len(result['checkpoints']) + 1, len(steps) + 1):
            step = steps[number - 1]
            result['checkpoints'].append({'step': number, 'checkpoint': step.get('checkpoint', f'CP{number:02d}'),
                                          'coverage_ids': step.get('coverage_ids', []), 'status': 'NOT_RUN'})
        result['exit_code'] = process.returncode
        result['completed_at'] = datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(timespec='seconds')
        (folder / 'actual.json').write_text(json.dumps(snapshots, indent=2), encoding='utf-8')
        (folder / 'expected.json').write_text(json.dumps(expectations, indent=2), encoding='utf-8')
        diff = ''
        if not result['passed'] and not record:
            diff = ''.join(difflib.unified_diff(
                json.dumps(expectations, indent=2).splitlines(keepends=True),
                json.dumps(snapshots, indent=2).splitlines(keepends=True),
                fromfile='expected.json', tofile='actual.json'))
        (folder / 'mismatch.diff').write_text(diff, encoding='utf-8')
        if record and result['passed']:
            (folder / 'candidate_expected.json').write_text(json.dumps({
                'test_folder': file.parent.name,
                'test_id': name,
                'snapshot_format_version': SNAPSHOT_FORMAT_VERSION,
                'case_sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
                'graphs': snapshots,
            }, indent=2), encoding='utf-8')
        (folder / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        (folder / 'console.log').write_text(''.join(transcript), encoding='utf-8')
        update_html_report()
        from generate_test_plan import generate
        generate(file.resolve())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=SUITES, help='Select one mode/direction/view suite')
    parser.add_argument('--ordered-suites', action='store_true', help='Run suites in coverage order, legacy cases last')
    parser.add_argument('--test-folder', help='Select an RTL workspace case folder')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--test-id')
    group.add_argument('--all', action='store_true')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--record', action='store_true', help='Capture candidate graphs without comparing or updating baselines')
    mode.add_argument('--approve', action='store_true', help='Approve previously reviewed candidate graphs without running main.py')
    args = parser.parse_args()
    try:
        files = select_cases(case_files(CASES), args.test_folder, args.test_id, args.suite, args.ordered_suites)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    failed = 0
    for file in files:
        try:
            result = approve_case(file) if args.approve else run_case(file, record=args.record)
            status = 'APPROVED' if args.approve else 'RECORDED' if args.record else 'PASS'
            print(f"{status if result['passed'] else 'FAIL'} {file.parent.name}/{result['test_id']}")
            if not result['passed']:
                print(result['error'])
                failed += 1
        except Exception as exc:
            print(f'FAIL {file.name}: {exc}')
            failed += 1
    return int(failed > 0)


if __name__ == '__main__':
    sys.exit(main())
