"""Small console adapters for the shared source resolver."""
from pathlib import Path
import shlex


def choose_target(choices):
    for issue in choices.issues:
        print('Unmapped RTL candidate: ' + issue)
    for number, target in enumerate(choices.targets, 1):
        label = target.selection.signal_id
        if target.selection.mode == 'bit':
            label += str(sorted(target.selection.bits))
        print(f'{number}. {target.rtl_signal.scope}.{target.rtl_signal.name} -> {label} ({target.mapping})')
        if target.rtl_bits is not None:
            print(f'   RTL bits: {sorted(target.rtl_bits)}')
        if target.note:
            print('   ' + target.note)
    if len(choices.targets) == 1:
        return choices.targets[0].selection
    while True:
        try:
            value = input(f'Choose RTL/netlist match (1-{len(choices.targets)}, q cancel): ').strip()
        except EOFError:
            raise ValueError('Ambiguous RTL selection; specify --source-instance / --source-scope or choose a match') from None
        if value.lower() == 'q':
            raise ValueError('RTL selection cancelled')
        if value.isdigit() and 1 <= int(value) <= len(choices.targets):
            return choices.targets[int(value) - 1].selection
        print('Choose a displayed match number, or q to cancel')


def print_sources(result):
    print(f'\nRTL source for {result.entity}')
    if result.rtl_bits is not None:
        print(f'RTL bits: {list(result.rtl_bits)}')
    for ref in result.references:
        loc = ref.location
        print(f'  {ref.kind}: {loc.file}:{loc.line}' + (f':{loc.column}' if loc.column else ''))
        print(f'    Instance: {ref.instance}    Symbol / operation: {ref.name}')
        # Locations remain useful when an export refers to a different machine.
        try:
            with Path(loc.file).open(encoding='utf-8') as stream:
                for number, line in enumerate(stream, 1):
                    if number == loc.line:
                        print(f'    {number} | {line.rstrip()}')
                        if loc.column:
                            print(' ' * (len(str(number)) + 7 + loc.column - 1) + '^')
                        break
        except OSError:
            print('    Source file is not available locally; preserved location shown above.')
    for note in result.notes:
        print('  ' + note)


def rtl_command(raw, resolver, parser, graph, current, cells):
    """Return a new selection for trace-rtl; source inspection never mutates state."""
    parts = shlex.split(raw)
    if not parts:
        return None
    command = parts[0].lower()
    if resolver is None:
        raise ValueError('RTL source navigation is not configured for this session')
    if command == 'rtl':
        if len(parts) == 1:
            print_sources(resolver.signal_sources(current, graph))
        elif len(parts) == 3 and parts[1].lower() == 'cell':
            value = parts[2]
            if value.isdigit():
                number = int(value)
                if not 1 <= number <= len(cells):
                    raise ValueError('Choose a number from the traversed cell list')
                cell_id = cells[number - 1].id
            else:
                cell_id = value
                if cell_id not in graph.model.cells and cell_id not in {c.id for c in cells}:
                    raise ValueError('Choose a cell displayed in this trace or the traversed cell list')
            print_sources(resolver.cell_sources(cell_id, graph))
        else:
            raise ValueError('Use rtl | rtl cell N | rtl cell INSTANCE:cell:NAME')
    elif command == 'trace-rtl':
        if len(parts) not in (4, 5):
            raise ValueError('Use trace-rtl FILE LINE COLUMN [INSTANCE]; quote paths containing spaces')
        try:
            line, column = int(parts[2]), int(parts[3])
        except ValueError:
            raise ValueError('RTL line and column must be positive one-based integers') from None
        return choose_target(resolver.from_source(parts[1], line, column,
                                                 instance=parts[4] if len(parts) == 5 else None))
    return None
