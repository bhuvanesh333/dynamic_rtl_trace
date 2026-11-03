"""Interactive terminal navigation for Slang RTL source dependencies."""
import json
from pathlib import Path
from .trace_engine import trace
from .schematic import schematic


def show_source(location, *, read=input, write=print):
    if not location:
        write('Source location unavailable'); return
    file = Path(location['file'])
    lines = file.read_text(encoding='utf-8').splitlines()
    line = location['line']
    write(f'{file}:{line}:{location["column"]}')
    for number in range(max(1, line - 1), min(len(lines), location['end_line'] + 1) + 1):
        write(f'{number:5} | {lines[number - 1]}')
        if number == line:
            write('        ' + ' ' * (location['column'] - 1) + '^')


def choose_selection(index, *, instance=None, signal=None, read=input, write=print):
    instances = sorted(index.instances)
    if instance is None:
        for n, path in enumerate(instances, 1): write(f'{n}. {path}')
        answer = read('Choose instance number or full path (q quit): ').strip()
        if answer.lower() == 'q': return None
        instance = instances[int(answer)-1] if answer.isdigit() and 1 <= int(answer) <= len(instances) else answer
    if instance not in index.instances: raise ValueError(f'Unknown instance: {instance}')
    candidates = sorted((s for s in index.symbols.values() if s['instance'] == instance), key=lambda s:s['id'])
    if signal is None:
        for n, s in enumerate(candidates, 1): write(f'{n}. {s["name"]} ({s.get("type", "")})')
        answer = read('Choose signal number or name (q quit): ').strip()
        if answer.lower() == 'q': return None
        signal = candidates[int(answer)-1]['id'] if answer.isdigit() and 1 <= int(answer) <= len(candidates) else answer
    matches = [s for s in candidates if signal in {s['name'], s['id']}]
    if len(matches) != 1: raise ValueError(f'Signal missing or ambiguous in {instance}: {signal}')
    return dict(symbol=matches[0]['id'], occurrences=[])


def navigate(index, root, direction='forward', *, depth=1, occurrence_only=False,
             include_control=True, include_events=False, view='paths', read=input, write=print):
    current, history = root, []
    write('RTL source tracing | conservative whole-signal dependencies')
    if index.diagnostics:
        write(f'Model limitations: {len(index.diagnostics)}; use issues to inspect. Results may be incomplete.')
    while True:
        result = trace(index, current, direction, depth=depth, occurrence_only=occurrence_only,
                       include_control=include_control, include_events=include_events)
        endpoints = result['endpoints']
        write(f'Current: {current["symbol"]} | {direction} | mode: {"occurrence" if occurrence_only else "signal"} | depth: {depth}')
        if view == 'graph':
            write(json.dumps(schematic(index, result), indent=2))
        for number, endpoint in enumerate(endpoints, 1):
            op = index.operations[endpoint['operation']]
            loc = op.get('source')
            source = f'{loc["file"]}:{loc["line"]}' if loc else 'source unavailable'
            write(f'{number}. {current["symbol"]} -> [{op["kind"]}; {endpoint["kind"]}; {source}] -> {endpoint["symbol"]}')
        if not endpoints:
            write('No indexed connections in this direction (check issues before treating this as a terminal).')
        try:
            choice = read('Choose connection, forward/backward, source [N], signal, occurrence, depth N, events on/off, control on/off, paths/graph, issues, b back, r root, q quit: ').strip()
        except (EOFError, KeyboardInterrupt):
            write(''); return
        command = choice.lower()
        if command == 'q': return
        if command in ('forward', 'backward'): direction = command
        elif command == 'b':
            if history: current = history.pop()
            else: write('Already at root')
        elif command == 'r': current = root; history.clear()
        elif command in ('signal', 'occurrence'): occurrence_only = command == 'occurrence'
        elif command in ('paths', 'graph'): view = command
        elif command == 'issues': write(json.dumps(index.diagnostics, indent=2))
        elif command.startswith('depth '):
            value = command[6:].strip()
            if value.isdigit() and int(value) >= 1: depth = int(value)
            else: write('Depth must be a positive integer')
        elif command in ('events on', 'events off'): include_events = command.endswith('on')
        elif command in ('control on', 'control off'): include_control = command.endswith('on')
        elif command == 'source' or command.startswith('source '):
            try:
                if command == 'source':
                    occurrences = current.get('occurrences', [])
                    loc = occurrences[0]['source'] if occurrences else index.symbols[current['symbol']].get('source')
                else:
                    number = int(command.split()[1])
                    if not 1 <= number <= len(endpoints): raise ValueError('Invalid connection number')
                    loc = endpoints[number - 1]['operation_source']
                show_source(loc, write=write)
            except (ValueError, OSError) as exc: write(f'Cannot display source: {exc}')
        elif command.isdigit() and 1 <= int(command) <= len(endpoints):
            endpoint = endpoints[int(command)-1]
            history.append(current)
            # Reached endpoints continue as variable selections; root preserves its source occurrence.
            current = dict(symbol=endpoint['symbol'], occurrences=[])
        elif command.startswith('bits'):
            write('Exact bit tracing is not supported by the Slang source backend; use whole-signal tracing.')
        else: write('Invalid selection')
