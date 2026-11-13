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


def navigate(parser, graph, direction=None, step_by_step=False):
    direction = direction or graph.direction
    root = graph.root_selection
    current = root
    history = []
    while True:
        paths = parser.trace(graph, current, direction, step_by_step=step_by_step)
        heading = f'Current: {label(graph, current)} | mode: {current.mode} | {direction}'
        print(heading)
        logger.info(heading)
        print_paths(graph, current, paths)
        endpoints = [endpoint for _, endpoint in paths]
        choice = input('Choose connection, bits N / H:L / all, signal, forward / backward, b back, r root, q quit: ').strip().lower()
        if choice == 'q':
            return
        if choice == 'r':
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
