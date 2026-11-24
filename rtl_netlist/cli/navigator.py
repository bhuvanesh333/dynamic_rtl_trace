"""Console navigation and log-only diagnostics, independent of netlist loading."""
from logger import logger
from rtl_netlist.models import TraceSelection


def label(graph, selection):
    signal = graph.signal(selection.signal_id)
    if signal.constant_value is not None:
        return signal.name
    if selection.mode == 'signal':
        return selection.signal_id
    return selection.signal_id + '[' + ','.join(map(str, sorted(selection.bits))) + ']'


def bit_selection(signal, value):
    if value == 'all':
        return TraceSelection.all_bits(signal)
    if ':' in value:
        bounds = value.split(':')
        if len(bounds) != 2:
            raise ValueError('Use bits H:L')
        return TraceSelection.for_range(signal, *map(int, bounds))
    bit = int(value)
    return TraceSelection.for_range(signal, bit, bit)


def print_paths(graph, current, paths):
    """Print numbered paths used by the interactive connection selector."""
    for number, (path, endpoint) in enumerate(paths, start=1):
        connection = label(graph, current)
        for edge in path:
            cell = edge.through_cell or edge.kind
            target_label = label(graph, edge.target_selection())
            if current.mode == 'signal':
                connection += f' -> [{cell}] -> {target_label}'
            else:
                mapping = ', '.join(f'{a}->{b}' for a, b in sorted(edge.bit_pairs))
                connection += f' -> [{cell}; bits {mapping}] -> {target_label}'
        print(f'{number}. {connection}')
        logger.info('%d. %s', number, connection)
    if not paths:
        print('End of this branch')


def print_cells(parser, graph):
    cells = parser.traversed_cells(graph)
    print_section('Traversed cells')
    if cells:
        for number, cell in enumerate(cells, 1):
            view = 'gate' if cell.id in graph.gate_view.active else 'structural'
            print(f'  {number}. {cell.id}')
            print(f'     Type: {cell.cell_type}    View: [{view}]')
            print()
    else:
        print('  No cells traversed yet.')
    return cells


def print_section(title):
    print(f'\n{title}\n{"-" * len(title)}')


def print_commands():
    print_section('Commands')
    print('  Connection   N')
    print('  Cell view    gates N | structural N | structural all | cells')
    print('  Bits         bits N | bits H:L | bits all | signal')
    print('  Direction    forward | backward')
    print('  Navigation   b back | r root | q quit')
    print('  RTL source   rtl | rtl cell N | rtl cell INSTANCE:cell:NAME')
    print('  From RTL     trace-rtl FILE LINE COLUMN [INSTANCE]')
    print()


def navigate(parser, graph, direction=None, step_by_step=False, *, source_resolver=None):
    direction = direction or graph.direction
    root = graph.root_selection
    current = root
    history = []
    while True:
        paths = parser.trace(graph, current, direction, step_by_step=step_by_step)
        heading = f'Current: {label(graph, current)} | mode: {current.mode} | {direction}'
        print('\n' + '=' * 72)
        print_section('Current selection')
        print(f'  Signal     {label(graph, current)}')
        print(f'  Mode       {current.mode}')
        print(f'  Direction  {direction}')
        logger.info(heading)
        print_section('Connection paths')
        print_paths(graph, current, paths)
        cells = print_cells(parser, graph)
        endpoints = [endpoint for _, endpoint in paths]
        print_commands()
        raw_choice = input('Enter command, or q quit: ').strip()
        choice = raw_choice.lower()
        if choice == 'q':
            return
        if choice and choice.split(maxsplit=1)[0] in ('rtl', 'trace-rtl'):
            from cross_probe.cli import rtl_command
            try:
                selected = rtl_command(raw_choice, source_resolver, parser, graph, current, cells)
                if selected is not None:
                    new_graph = parser.start_trace(selected, direction)
                    graph = new_graph
                    root = current = selected
                    history.clear()
                    print('Started a new structural trace from the RTL selection')
            except (ValueError, OSError, RuntimeError) as exc:
                print(f'Cannot navigate RTL source: {exc}')
            continue
        if choice == 'cells':
            continue
        elif choice == 'gates' or choice.startswith('gates ') or choice == 'structural' or choice.startswith('structural '):
            command, _, value = choice.partition(' ')
            try:
                if command == 'structural' and value.strip() == 'all':
                    parser.collapse_cell(graph)
                    print('Restored all cells to structural view')
                else:
                    number = int(value)
                    if not 1 <= number <= len(cells):
                        raise ValueError('Choose a number from the traversed cell list')
                    cell = cells[number - 1]
                    if command == 'gates':
                        print(f'Expanding {cell.id} into gates...', flush=True)
                        parser.expand_cell(graph, cell.id)
                    else:
                        parser.collapse_cell(graph, cell.id)
                    print(f'{cell.id}: {"gate" if command == "gates" else "structural"} view')
            except (ValueError, OSError, RuntimeError) as exc:
                print(f'Cannot switch cell view: {exc}')
                continue
            # A collapsed gate or expanded submodule can remove the current
            # endpoint. Return to the nearest surviving navigation selection.
            history = [item for item in history if item.signal_id in graph.nodes]
            if current.signal_id not in graph.nodes:
                current = history.pop() if history else root
        elif choice == 'r':
            current = root
            history.clear()
        elif choice == 'b':
            if history:
                current = history.pop()
            else:
                print('Already at root')
        elif choice in ('forward', 'backward'):
            direction = choice
            graph.direction = direction
        elif choice == 'signal':
            if current.mode != 'signal':
                history.append(current)
                current = TraceSelection(current.signal_id)
        elif choice == 'bits' or choice.startswith('bits '):
            try:
                selected = bit_selection(graph.signal(current.signal_id), choice[4:].strip())
            except ValueError as exc:
                print(f'Invalid bit selection: {exc}')
                continue
            history.append(current)
            current = selected
        elif choice.isdigit() and 1 <= int(choice) <= len(endpoints):
            history.append(current)
            current = endpoints[int(choice) - 1]
        else:
            print('Invalid selection')
