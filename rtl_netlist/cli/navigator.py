"""Console navigation and log-only diagnostics, independent of netlist loading."""
import json

from logger import logger
from rtl_netlist.models import TraceSelection
from rtl_netlist.cli.traversal_metrics import TraversalMetrics


def report_traversal(metrics, graph, step, selection, direction, path_count):
    total_edges = sum(len(outgoing) for outgoing in graph.outgoing_edges.values())
    logger.info(
        'Traversal %d | %s | mode=%s | signal=%s | time=%.3f ms | '
        'new_nodes=%d | new_edges=%d | new_bit_pairs=%d | total_nodes=%d | total_edges=%d | paths=%d',
        step, direction, selection.mode, selection.signal_id, metrics.seconds * 1000,
        len(metrics.created_nodes), len(metrics.created_edges), metrics.new_bit_pairs,
        len(graph.nodes), total_edges, path_count)
    for node in metrics.created_nodes:
        logger.info('  Created node: %s', node)
    for edge in metrics.created_edges:
        logger.info('  Created edge: %s', edge)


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


def graph_snapshot(graph, current, direction, paths):
    """Return accumulated topology and separate selection-specific trace paths."""
    def edge_data(edge):
        cell = graph.model.cells.get(edge.through_cell)
        data = {
            'source': edge.source, 'target': edge.target,
            'cell': edge.through_cell, 'cell_type': cell.cell_type if cell else None,
            'kind': edge.kind, 'direction': edge.direction,
        }
        if hasattr(edge, 'bit_pairs'):
            data['bit_pairs'] = [list(pair) for pair in sorted(edge.bit_pairs)]
        return data

    edges = []
    for edge in sorted(graph.edges, key=lambda e: (
            e.source, e.target, e.through_cell or '', e.direction, e.kind)):
        data = edge_data(edge)
        data['cached_bit_pairs'] = [list(pair) for pair in sorted(graph.bit_mappings.get(edge, ()))]
        edges.append(data)
    return {
        'current': {'signal': current.signal_id, 'mode': current.mode,
                    'bits': sorted(current.bits), 'direction': direction},
        'nodes': [{'id': node_id, 'hidden': graph.signal(node_id).hidden,
                   'constant_value': graph.signal(node_id).constant_value}
                  for node_id in sorted(graph.nodes)],
        'edges': edges,
        'paths': [{'number': number, 'endpoint': endpoint.signal_id,
                   'endpoint_bits': sorted(endpoint.bits),
                   'edges': [edge_data(edge) for edge in path]}
                  for number, (path, endpoint) in enumerate(paths, 1)],
    }


def print_graph(graph, current, direction, paths):
    """Print deterministic JSON including hidden nodes and cell identities."""
    print(json.dumps(graph_snapshot(graph, current, direction, paths), indent=2))


def navigate(parser, graph, direction=None, step_by_step=False, *, initial_metrics=None,
             view='paths'):
    if view not in ('paths', 'graph'):
        raise ValueError('View must be paths or graph')
    direction = direction or graph.direction
    root = graph.root_selection
    current = root
    history = []
    step = 0
    while True:
        metrics = initial_metrics if initial_metrics is not None else TraversalMetrics()
        initial_metrics = None
        with metrics, graph.observe(metrics):
            paths = parser.trace(graph, current, direction, step_by_step=step_by_step)
        step += 1
        report_traversal(metrics, graph, step, current, direction, len(paths))
        heading = f'Current: {label(graph, current)} | mode: {current.mode} | {direction}'
        print(heading)
        logger.info(heading)
        if view == 'graph':
            print_graph(graph, current, direction, paths)
        else:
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
            # Refinement belongs to the timed traversal, not command parsing.
            history.append(current)
            current = selected
        elif choice.isdigit() and 1 <= int(choice) <= len(endpoints):
            history.append(current)
            current = endpoints[int(choice) - 1]
        else:
            print('Invalid selection')
