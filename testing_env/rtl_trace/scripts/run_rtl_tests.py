"""Run main.py RTL source-location queries and compare the parsed dependency report."""
import argparse
from datetime import datetime, timedelta, timezone
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
CASES = BASE / 'cases'
RESULTS = BASE / 'results'
NAME_CHARS = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-'


def expected_path(file, step, number):
    path = (Path(file).parent / step.get('expected_file',
            f'expected/{Path(file).stem}_step{number}.json')).resolve()
    if BASE not in path.parents:
        raise ValueError('Expected files must stay inside testing_env/rtl_trace')
    return path


def position(text):
    """'<path>:<line>:<col>' -> 'repo/relative/path:line:col' using forward slashes."""
    path, line, column = text.strip().rsplit(':', 2)
    path = Path(path)
    if path.is_absolute():
        try:
            path = path.relative_to(ROOT)
        except ValueError:
            pass
    return f'{path.as_posix()}:{line}:{column}'


def parse_report(text, exit_code):
    """Turn the console report into stable data. Index and AST IDs are left out on purpose."""
    report = {'exit_code': exit_code, 'matches': []}
    match = dependency = None
    for line in text.splitlines():
        found = re.match(r'RTL index: (\d+) instances, (\d+) signals, (\d+) assignments, (\d+) analysis issues', line)
        if found:
            report['index'] = dict(zip(('instances', 'signals', 'assignments', 'issues'), map(int, found.groups())))
        elif re.match(r'RTL source match \d+: (\S+)', line):
            match = {'instance': line.split(': ', 1)[1].strip(), 'dependencies': []}
            report['matches'].append(match)
            dependency = None
        elif match is not None and (found := re.match(r'Signal: (\S+) \((\w+), (.+), module (\S+)\)$', line)):
            match.update(signal=found.group(1), direction=found.group(2), type=found.group(3), module=found.group(4))
        elif match is not None and line.startswith('Declared at:'):
            match['declared'] = position(line.split(':', 1)[1])
        elif match is not None and (found := re.match(r'\d+\. (\S+) \((\w+), source index \d+\)$', line)):
            dependency = {'signal': found.group(1), 'role': found.group(2), 'used': []}
            match['dependencies'].append(dependency)
        elif dependency is not None and line.strip().startswith('declared at:'):
            dependency['declared'] = position(line.split(':', 1)[1])
        elif dependency is not None and line.strip().startswith('used at:'):
            dependency['used'].append(position(line.split(':', 1)[1]))
        elif dependency is not None and line.strip().startswith('Next source:'):
            location = line.split(':', 1)[1].strip()
            dependency['next_source'] = (None if location == 'unavailable in AST export'
                                         else position(location))
        elif dependency is not None and line.strip().startswith('Next module:'):
            dependency['next_module'] = line.split(':', 1)[1].strip()
        elif dependency is not None and (found := re.match(r'\s+(assignment|port_input|port_output) at: (.*)$', line)):
            dependency['via_kind'], dependency['via'] = found.group(1), position(found.group(2))
        elif line.startswith('Run failed:'):
            report['error'] = line[len('Run failed:'):].strip().replace('\\', '/')
    return report


def next_signals(report):
    """All next drivers (backward) or loads (forward) with their source info, across matches."""
    if report.get('exit_code') or 'error' in report:
        raise AssertionError(f"query failed: {report.get('error', 'exit code ' + str(report.get('exit_code')))}")
    return [dep for match in report['matches'] for dep in match['dependencies']]


def validate_case(file, case):
    name = case.get('test_id')
    if not isinstance(name, str) or not name or any(c not in NAME_CHARS for c in name):
        raise ValueError('Invalid test_id')
    if Path(file).stem != name:
        raise ValueError('Case filename must match test_id')
    steps = case.get('steps')
    if not isinstance(steps, list) or not steps:
        raise ValueError('steps must be a nonempty list')
    for step in steps:
        select = step.get('select') if isinstance(step, dict) else None
        if not isinstance(select, dict) or not isinstance(select.get('file'), str) or not select['file'].strip():
            raise ValueError('Each step needs select.file')
        for key in ('line', 'column'):
            if type(select.get(key)) is not int or select[key] < 1:
                raise ValueError(f'select.{key} must be a positive integer')
        if 'module' in select and (not isinstance(select['module'], str) or not select['module'].strip()):
            raise ValueError('select.module must be nonempty; omit it when unused')
        if step.get('direction') not in ('forward', 'backward'):
            raise ValueError('Each step needs direction forward or backward')
    paths = [expected_path(file, step, i) for i, step in enumerate(steps, 1)]
    if len(set(paths)) != len(paths):
        raise ValueError('Each step must have a distinct expected_file')
    if float(case.get('timeout_seconds', 60)) <= 0:
        raise ValueError('timeout_seconds must be positive')
    return steps


def build_command(case, step, regenerate):
    arguments = {**case.get('arguments', {}), **step.get('arguments', {})}
    select = step['select']
    command = [sys.executable, '-u', str(ROOT / 'main.py'), '--ast', '--no-schematic']
    if regenerate or arguments.get('slang', False):
        for key in ('rtl_workspace', 'output_dir'):
            if not arguments.get(key):
                raise ValueError(f'arguments.{key} is required to regenerate the AST with Slang')
        command += ['--rerun-ast', '--rtl-workspace', str(arguments['rtl_workspace']),
                    '--output-dir', str(arguments['output_dir'])]
        if arguments.get('top'):
            command += ['--top', str(arguments['top'])]
    else:
        ast_file = arguments.get('ast_file')
        if not ast_file:
            raise ValueError('arguments.ast_file is required when Slang regeneration is off')
        if not (ROOT / ast_file).is_file():
            raise ValueError(f'AST file not found: {ast_file}; run the case with --regenerate-ast')
        command += ['--no-rerun-ast', '--ast-file', str(ast_file)]
    command += ['--source-file', select['file'], '--source-line', str(select['line']),
                '--source-column', str(select['column']), '--direction', step['direction']]
    if select.get('module'):
        command += ['--module', select['module']]
    return command


def compare(actual, expected, path='report'):
    """Compare specified fields; arrays must have the same length, in any order.

    Every expected entry (for example each end signal) must match a different
    actual entry, so a signal with several drivers or loads lists them all and
    the order does not matter.
    """
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key, value in expected.items():
            if key not in actual:
                raise AssertionError(f'{path}: missing {key}')
            compare(actual[key], value, f'{path}.{key}')
    elif isinstance(expected, list) and isinstance(actual, list):
        if len(actual) != len(expected):
            raise AssertionError(f'{path}: expected {len(expected)} entries, got {len(actual)}')
        unused = list(range(len(actual)))
        for index, e in enumerate(expected):
            first_error = None
            for position in unused:
                try:
                    compare(actual[position], e, f'{path}[{index}]')
                except AssertionError as exc:
                    first_error = first_error or exc
                else:
                    unused.remove(position)
                    break
            else:
                label = e.get('signal', e) if isinstance(e, dict) else e
                raise AssertionError(f'{path}[{index}]: no actual entry matches {label!r} ({first_error})')
    elif type(actual) is not type(expected) or actual != expected:
        raise AssertionError(f'{path}: expected {expected!r}, got {actual!r}')


def approve_case(file):
    file = Path(file)
    case = json.loads(file.read_text(encoding='utf-8'))
    candidate = json.loads((RESULTS / file.stem / 'candidate_expected.json').read_text(encoding='utf-8'))
    if candidate['case_sha256'] != hashlib.sha256(file.read_bytes()).hexdigest():
        raise ValueError('Case changed since recording; record it again before approval')
    for item in candidate['reports']:
        number = item['step']
        path = expected_path(file, case['steps'][number - 1], number)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(item['report'], indent=2), encoding='utf-8')
    return {'test_id': case['test_id'], 'passed': True}


def run_case(file, record=False, regenerate=False):
    file = Path(file)
    case = json.loads(file.read_text(encoding='utf-8'))
    steps = validate_case(file, case)
    name = case['test_id']
    timeout = float(case.get('timeout_seconds', 60))
    folder = RESULTS / name
    folder.mkdir(parents=True, exist_ok=True)
    if record:
        (folder / 'candidate_expected.json').unlink(missing_ok=True)
    result = {'test_id': name, 'passed': False, 'status': 'FAIL', 'checkpoints': [], 'sessions': []}
    snapshots, expectations, transcript = [], [], []
    try:
        for number, step in enumerate(steps, 1):
            result['step'] = number
            checkpoint = {'step': number, 'status': 'FAIL'}
            result['checkpoints'].append(checkpoint)
            command = build_command(case, step, regenerate and number == 1)
            result['sessions'].append(command)
            try:
                process = subprocess.run(
                    command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                    encoding='utf-8', errors='replace', timeout=timeout,
                    env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
            except subprocess.TimeoutExpired:
                raise AssertionError(f'Step {number} timed out after {timeout:g} seconds') from None
            transcript.append(f"### step {number} {step.get('checkpoint', '')}\n$ {' '.join(command)}\n{process.stdout}\n")
            report = parse_report(process.stdout, process.returncode)
            snapshots.append({'step': number, 'report': report})
            if not record:
                expected = json.loads(expected_path(file, step, number).read_text(encoding='utf-8'))
                expectations.append({'step': number, 'report': expected})
                # A plain list is the short form: only the next driver/load source info.
                compare(next_signals(report) if isinstance(expected, list) else report,
                        expected, f'step[{number}].report')
            checkpoint['status'] = 'RECORDED' if record else 'PASS'
        result['passed'] = True
        result['status'] = 'RECORDED' if record else 'PASS'
    except Exception as exc:
        result['error'] = str(exc)
    finally:
        result['completed_at'] = datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(timespec='seconds')
        (folder / 'actual.json').write_text(json.dumps(snapshots, indent=2), encoding='utf-8')
        (folder / 'expected.json').write_text(json.dumps(expectations, indent=2), encoding='utf-8')
        diff = ''.join(difflib.unified_diff(
            json.dumps(expectations, indent=2).splitlines(keepends=True),
            json.dumps(snapshots, indent=2).splitlines(keepends=True),
            fromfile='expected.json', tofile='actual.json'))
        (folder / 'mismatch.diff').write_text(diff if not result['passed'] and not record else '', encoding='utf-8')
        if record and result['passed']:
            (folder / 'candidate_expected.json').write_text(json.dumps({
                'case_sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
                'reports': snapshots,
            }, indent=2), encoding='utf-8')
        (folder / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        (folder / 'console.log').write_text(''.join(transcript), encoding='utf-8')
        from generate_test_plan import generate
        generate(file.resolve().parent)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--test-id')
    group.add_argument('--all', action='store_true')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--record', action='store_true', help='Capture candidate reports without comparing or updating baselines')
    mode.add_argument('--approve', action='store_true', help='Approve previously reviewed candidate reports without running main.py')
    parser.add_argument('--regenerate-ast', action='store_true',
                        help="Regenerate each case's AST with Slang in its first step (needs the Slang environment)")
    args = parser.parse_args()
    files = sorted(path for path in CASES.glob('*/*.json') if path.parent.name == path.stem)
    if args.test_id:
        files = [f for f in files if json.loads(f.read_text(encoding='utf-8'))['test_id'] == args.test_id]
    if not files:
        parser.error('No matching cases')
    failed = 0
    for file in files:
        try:
            result = approve_case(file) if args.approve else run_case(file, args.record, args.regenerate_ast)
        except (OSError, ValueError, KeyError) as exc:
            result = {'test_id': file.stem, 'passed': False, 'error': str(exc)}
        label = 'APPROVED' if args.approve and result['passed'] else (
            result.get('status', 'PASS') if result['passed'] else 'FAIL')
        print(f"{label} {result['test_id']}" + ('' if result['passed'] else f": {result.get('error', '')}"))
        failed += not result['passed']
    raise SystemExit(1 if failed else 0)


if __name__ == '__main__':
    main()
