"""Discover cases identified by workspace folder and local case ID."""
import json
from pathlib import Path
import re

from suite_policy import SUITES, validate_metadata


def case_id(path):
    """Read the stable case ID from a short or descriptive filename."""
    match = re.fullmatch(r'((?:C|TC)\d{3,})(?:_[a-z0-9]+(?:_[a-z0-9]+)*)?', Path(path).stem)
    return match[1] if match else None


def case_files(cases_dir):
    cases_dir = Path(cases_dir)
    project_root = cases_dir.resolve().parents[2]
    files = sorted(path for path in cases_dir.glob('*/*.json')
                   if case_id(path))
    ids, groups, workspaces, outputs, expectations = {}, {}, {}, {}, {}
    for path in files:
        case = json.loads(path.read_text(encoding='utf-8'))
        validate_metadata(case)
        test_id = case.get('test_id')
        if test_id != case_id(path):
            raise ValueError(f'{path}: case filename ID must match test_id')
        identity = (path.parent.resolve(), test_id)
        if identity in ids:
            raise ValueError(f'Duplicate case {path.parent.name}/{test_id}')
        ids[identity] = path
        arguments = case['arguments']
        resolved = []
        for name in ('rtl_workspace', 'yosys_output'):
            value = arguments.get(name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'{path}: {name} must be a nonempty path')
            resolved.append((project_root / Path(value)).resolve())
        workspace, output = resolved
        group = path.parent.resolve()
        mapping = (workspace, output)
        if group in groups and groups[group] != mapping:
            raise ValueError(f'{path}: one case folder must use one RTL workspace and Yosys output')
        if workspace in workspaces and workspaces[workspace] != group:
            raise ValueError(f'{path}: RTL workspace already belongs to {workspaces[workspace]}')
        if output in outputs and outputs[output] != workspace:
            raise ValueError(f'{path}: different RTL workspaces cannot share a Yosys output')
        groups[group] = mapping
        workspaces[workspace] = group
        outputs[output] = workspace
        for number, step in enumerate(case.get('steps', []), 1):
            for name in ('rtl_workspace', 'yosys_output'):
                if name in step.get('arguments', {}):
                    raise ValueError(f'{path}: steps must not override {name}')
            expected = (path.parent / step.get('expected_file',
                        f'expected/{test_id}_step{number}.json')).resolve()
            if (path.parent / 'expected').resolve() not in expected.parents:
                raise ValueError(f'{path}: expected files must stay inside the group expected directory')
            if expected in expectations:
                raise ValueError(f'{path}: expected file shared by checkpoints: {expected}')
            expectations[expected] = (path, number)
    return files


def case_key(path):
    """Relative artifact path, shared by recording, approval and reports."""
    path = Path(path)
    return Path(path.parent.name) / path.stem


def select_cases(files, test_folder=None, test_id=None, suite=None, ordered_suites=False):
    files = [path for path in files
             if (test_folder is None or path.parent.name == test_folder)
             and (test_id is None or test_id in (case_id(path), path.stem))]
    if suite is not None or ordered_suites:
        suites = {path: json.loads(path.read_text(encoding='utf-8')).get('suite') for path in files}
        if suite is not None:
            files = [path for path in files if suites[path] == suite]
        if ordered_suites:
            order = {name: number for number, name in enumerate(SUITES)}
            files = sorted(files, key=lambda path: (
                order.get(suites[path], len(SUITES)), path.parent.name, path.stem))
    if not files:
        raise ValueError('No matching case JSON files')
    if test_id is not None and len(files) > 1:
        raise ValueError(f'Ambiguous test ID {test_id}; specify --test-folder')
    return files


def find_case(cases_dir, test_id, test_folder=None):
    return select_cases(case_files(cases_dir), test_folder, test_id)[0]
