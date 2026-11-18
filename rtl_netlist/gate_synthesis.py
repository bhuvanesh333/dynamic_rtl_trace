"""Synthesize one structural cell without changing the source netlist."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import quote

from tool_environment import tool_environment


def isolate_cell(modules, module_name, cell_name):
    """Return a standalone wrapper and only the module definitions it needs."""
    cell = deepcopy(modules[module_name]['cells'][cell_name])
    directions = cell.get('port_directions')
    if not directions and cell['type'] in modules:
        directions = {name: port['direction']
                      for name, port in modules[cell['type']]['ports'].items()}
        cell['port_directions'] = directions
    if not directions or any(pin not in directions for pin in cell['connections']):
        raise ValueError('Selected cell has incomplete port direction information')
    if 'inout' in directions.values():
        raise ValueError('Gate expansion does not support inout cell ports')
    parts = (module_name, cell['type'].lstrip('$'), cell_name)
    top = '__'.join(quote(part, safe='_$') for part in parts) + '__gate_level'
    while top in modules:
        top += '_'
    definitions = {}
    pending = [cell['type']]
    while pending:
        name = pending.pop()
        if name not in modules or name in definitions:
            continue
        module = deepcopy(modules[name])
        module.get('attributes', {}).pop('top', None)
        definitions[name] = module
        pending.extend(child['type'] for child in module.get('cells', {}).values())
    ports = {pin: {'direction': directions[pin], 'bits': list(bits)}
             for pin, bits in cell['connections'].items()}
    definitions[top] = {
        'attributes': {'top': '1', 'gate_view_parent': module_name,
                       'gate_view_cell': cell_name, 'gate_view_type': cell['type']},
        'ports': ports, 'cells': {cell_name: cell},
        'netnames': {pin: {'hide_name': 0, 'bits': port['bits'], 'attributes': {}}
                     for pin, port in ports.items()},
    }
    return {'modules': definitions}, top


def synthesis_commands(input_name, top, output_name='gate_level.json'):
    # JSON quoting also escapes quotes and backslashes in paths for Yosys.
    return '\n'.join([
        f'read_json {json.dumps(str(input_name))}',
        f'synth -top {top} -flatten', 'check',
        f'write_json {json.dumps(str(output_name))}', '',
    ])


def synthesize_cell(modules, module_name, cell_name, yosys_executable=None):
    executable = str(yosys_executable) if yosys_executable else shutil.which('yosys')
    if not executable:
        raise FileNotFoundError('Yosys is not configured; set tools.yosys')
    executable = shutil.which(executable) or str(Path(executable).resolve())
    if not Path(executable).is_file():
        raise FileNotFoundError(f'Yosys executable not found: {executable}')
    netlist, top = isolate_cell(modules, module_name, cell_name)
    with TemporaryDirectory(prefix='rtl_cell_gates_') as directory:
        work = Path(directory)
        (work / 'cell.json').write_text(json.dumps(netlist), encoding='utf-8')
        (work / 'gates.ys').write_text(synthesis_commands('cell.json', top), encoding='utf-8')
        try:
            result = subprocess.run(
                [executable, '-s', 'gates.ys'], cwd=work,
                env=tool_environment(executable), capture_output=True, text=True,
                errors='replace', timeout=120, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError('Gate synthesis timed out after 120 seconds') from exc
        if result.returncode:
            detail = (result.stderr or result.stdout)[-4000:]
            raise RuntimeError(f'Gate synthesis failed (exit {result.returncode}):\n{detail}')
        module = json.loads((work / 'gate_level.json').read_text(encoding='utf-8'))['modules'][top]
    # Flattening can retain source-scope metadata cells; these have no gates/pins.
    module['cells'] = {name: data for name, data in module.get('cells', {}).items()
                       if data['type'] != '$scopeinfo'}
    if any(data['type'] in modules or not data['type'].startswith('$_')
           for data in module.get('cells', {}).values()):
        raise ValueError('Selected cell could not be fully mapped to generic gates')
    return module
