"""Run main.py conversations and compare graph JSON at every prompt."""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
CASES = Path(__file__).with_name('cases')
RESULTS = Path(__file__).with_name('results')


def expected_path(file, step, number):
    path = (Path(file).parent / step.get('expected_file',
            f'expected/{Path(file).stem}_step{number}.json')).resolve()
    if Path(__file__).resolve().parent not in path.parents:
        raise ValueError('Expected files must stay inside testing_env')
    return path


def approve_case(file):
    file = Path(file)
    case = json.loads(file.read_text(encoding='utf-8'))
    candidate = json.loads((RESULTS / file.stem / 'candidate_expected.json').read_text(encoding='utf-8'))
    if candidate['case_sha256'] != hashlib.sha256(file.read_bytes()).hexdigest():
        raise ValueError('Case changed since recording; record it again before approval')
    for item in candidate['graphs']:
        number = item['step']
        path = expected_path(file, case['steps'][number - 1], number)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(item['graph'], indent=2), encoding='utf-8')
    return {'test_id': case['test_id'], 'passed': True}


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
    name = case['test_id']
    if not name or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in name):
        raise ValueError('Invalid test_id')
    if file.stem != name:
        raise ValueError('Case filename must match test_id')
    arguments = dict(case['arguments'])
    enabled = arguments.pop('yosys', False)
    if not isinstance(enabled, bool):
        raise ValueError('yosys must be a boolean')
    arguments['view'] = 'graph'
    command = [sys.executable, '-u', str(ROOT / 'main.py'), f'yosys={str(enabled).lower()}']
    for key, value in arguments.items():
        command += ['--' + key.replace('_', '-'), 'None' if value is None else str(value)]
    timeout = float(case.get('timeout_seconds', 30))
    if timeout <= 0:
        raise ValueError('timeout_seconds must be positive')
    folder = RESULTS / name
    folder.mkdir(parents=True, exist_ok=True)
    if record:
        (folder / 'candidate_expected.json').unlink(missing_ok=True)
    result = {'test_id': name, 'passed': False, 'command': command}
    snapshots, transcript, expectations = [], [], []
    events = queue.Queue()
    process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding='utf-8', errors='replace',
        env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})

    def read():
        try:
            while True:
                char = process.stdout.read(1)
                if not char:
                    break
                events.put(char)
        finally:
            events.put(None)

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        for number, step in enumerate(case['steps'], 1):
            result['step'] = number
            prompt = step.get('wait_for', 'q quit: ')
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
            if step.get('check_graph', True):
                start = segment.rfind('{\n  "current":')
                if start < 0:
                    raise AssertionError('No graph JSON found before prompt')
                graph, _ = json.JSONDecoder().raw_decode(segment[start:])
                snapshots.append({'step': number, 'graph': graph})
                if not record:
                    expected = json.loads(expected_path(file, step, number).read_text(encoding='utf-8'))
                    expectations.append({'step': number, 'graph': expected})
                    compare(graph, expected)
            process.stdin.write(str(step['input']) + '\n')
            process.stdin.flush()
        process.stdin.close()
        process.wait(timeout=timeout)
        expected_exit = case.get('expected_exit_code', 0)
        if process.returncode != expected_exit:
            raise AssertionError(f'Expected exit {expected_exit}, got {process.returncode}')
        result['passed'] = True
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
        result['exit_code'] = process.returncode
        (folder / 'actual.json').write_text(json.dumps(snapshots, indent=2), encoding='utf-8')
        (folder / 'expected.json').write_text(json.dumps([
            item for item in expectations
        ], indent=2), encoding='utf-8')
        diff = ''.join(difflib.unified_diff(
            json.dumps(expectations, indent=2).splitlines(keepends=True),
            json.dumps(snapshots, indent=2).splitlines(keepends=True),
            fromfile='expected.json', tofile='actual.json'))
        (folder / 'mismatch.diff').write_text(diff if not result['passed'] and not record else '', encoding='utf-8')
        if record and result['passed']:
            if not snapshots:
                result['passed'] = False
                result['error'] = 'No graphs captured; nothing to approve'
            else:
                (folder / 'candidate_expected.json').write_text(json.dumps({
                    'case_sha256': hashlib.sha256(file.read_bytes()).hexdigest(),
                    'graphs': snapshots,
                }, indent=2), encoding='utf-8')
        (folder / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        (folder / 'console.log').write_text(''.join(transcript), encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--test-id')
    group.add_argument('--all', action='store_true')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--record', action='store_true', help='Capture candidate graphs without comparing or updating baselines')
    mode.add_argument('--approve', action='store_true', help='Approve previously reviewed candidate graphs without running main.py')
    args = parser.parse_args()
    files = sorted(path for path in CASES.glob('*/*.json')
                   if path.parent.name == path.stem)
    if args.test_id:
        files = [f for f in files if json.loads(f.read_text(encoding='utf-8'))['test_id'] == args.test_id]
    if not files:
        parser.error('No matching cases')
    failed = 0
    for file in files:
        try:
            result = approve_case(file) if args.approve else run_case(file, record=args.record)
            status = 'APPROVED' if args.approve else 'RECORDED' if args.record else 'PASS'
            print(f"{status if result['passed'] else 'FAIL'} {result['test_id']}")
            if not result['passed']:
                print(result['error'])
                failed += 1
        except Exception as exc:
            print(f'FAIL {file.name}: {exc}')
            failed += 1
    return int(failed > 0)


if __name__ == '__main__':
    sys.exit(main())
