"""Selection-specific test artifacts derived only from current trace paths."""
from copy import deepcopy
import json

SNAPSHOT_FORMAT_VERSION = 2
EDGE_FIELDS = ('source', 'target', 'cell', 'cell_type', 'kind', 'direction')


def validate_navigation(previous, current, command):
    """A connection choice starts a new trace at that connection's endpoint."""
    command = command.strip()
    if not command.isdigit():
        return
    selected = next((path for path in previous['paths']
                     if path['number'] == int(command)), None)
    if selected is None:
        return  # Invalid connection commands are handled by the CLI.
    expected = {
        'signal': selected['endpoint'],
        'mode': previous['current']['mode'],
        'bits': selected['endpoint_bits'],
        'direction': previous['current']['direction'],
    }
    if current['current'] != expected:
        raise ValueError('Selected connection must start a new trace at its target: '
                         f'expected {expected}, got {current["current"]}')


def capture_trace(graph, current, direction, paths):
    """Serialize the current routes, without walking accumulated graph state."""
    nodes = {current.signal_id}
    routes = []
    for number, (path, endpoint) in enumerate(paths, 1):
        edges = []
        for edge in path:
            nodes.update((edge.source, edge.target))
            cell = graph.model.cells.get(edge.through_cell)
            data = dict(source=edge.source, target=edge.target,
                        cell=edge.through_cell, cell_type=cell.cell_type if cell else None,
                        kind=edge.kind, direction=edge.direction)
            if hasattr(edge, 'bit_pairs'):
                data['bit_pairs'] = [list(pair) for pair in sorted(edge.bit_pairs)]
            edges.append(data)
        nodes.add(endpoint.signal_id)
        routes.append(dict(number=number, endpoint=endpoint.signal_id,
                           endpoint_bits=sorted(endpoint.bits), edges=edges))
    return trace_snapshot({
        'current': dict(signal=current.signal_id, mode=current.mode,
                        bits=sorted(current.bits), direction=direction),
        'nodes': [dict(id=node, hidden=graph.signal(node).hidden,
                       constant_value=graph.signal(node).constant_value)
                  for node in sorted(nodes)],
        'paths': routes,
    })


def path_text(snapshot):
    """Readable numbered routes matching the application's path display."""
    current = snapshot['current']
    nodes = {node['id']: node for node in snapshot['nodes']}

    def label(signal, bits):
        value = nodes[signal]['constant_value']
        if value is not None:
            return f"1'b{value}"
        if current['mode'] == 'signal':
            return signal
        return signal + '[' + ','.join(map(str, sorted(bits))) + ']'

    lines = []
    for path in snapshot['paths']:
        text = label(current['signal'], current['bits'])
        for edge in path['edges']:
            cell = edge['cell'] or edge['kind']
            pairs = edge.get('bit_pairs', [])
            target = label(edge['target'], {b for _, b in pairs})
            if current['mode'] == 'bit':
                mapping = ', '.join(f'{a}->{b}' for a, b in pairs)
                cell += f'; bits {mapping}'
            text += f' -> [{cell}] -> {target}'
        lines.append(f"{path['number']}. {text}")
    return lines


def trace_snapshot(graph, endpoint=None):
    """Keep only current paths and their referenced nodes, cells and edges."""
    current = deepcopy(graph['current'])
    paths = graph['paths']
    if endpoint is not None:
        if not isinstance(endpoint, str) or not endpoint:
            raise ValueError('trace_endpoint must be a nonempty signal ID')
        paths = [path for path in paths if path['endpoint'] == endpoint]
        if not paths:
            raise ValueError(f'trace_endpoint {endpoint!r} has no current trace path')
    node_ids = {current['signal']}
    nodes = {node['id']: node for node in graph['nodes']}
    cells, edges, projected_paths = {}, {}, []
    for path in paths:
        projected = {key: deepcopy(path[key]) for key in ('number', 'endpoint', 'endpoint_bits')}
        projected['edges'] = []
        previous = current['signal']
        for raw in path['edges']:
            edge = {key: raw[key] for key in EDGE_FIELDS}
            if edge['source'] != previous:
                raise ValueError('Trace path edges must connect from the current signal')
            previous = edge['target']
            node_ids.update((edge['source'], edge['target']))
            if edge['cell'] is not None:
                cell = {'id': edge['cell'], 'cell_type': edge['cell_type']}
                if edge['cell'] in cells and cells[edge['cell']] != cell:
                    raise ValueError(f'Conflicting cell types for {edge["cell"]}')
                cells[edge['cell']] = cell
            if 'bit_pairs' in raw:
                edge['bit_pairs'] = [list(pair) for pair in sorted({tuple(pair) for pair in raw['bit_pairs']})]
            projected['edges'].append(deepcopy(edge))
            key = tuple(edge[field] for field in EDGE_FIELDS)
            if key not in edges:
                edges[key] = edge
            elif 'bit_pairs' in edge:
                merged = {tuple(pair) for pair in edges[key].get('bit_pairs', [])}
                merged.update(map(tuple, edge['bit_pairs']))
                edges[key]['bit_pairs'] = [list(pair) for pair in sorted(merged)]
        if previous != path['endpoint']:
            raise ValueError('Trace path must end at its declared endpoint')
        node_ids.add(path['endpoint'])
        projected_paths.append(projected)
    missing = node_ids - nodes.keys()
    if missing:
        raise ValueError(f'Trace references missing signal nodes: {sorted(missing)}')
    return {
        'format_version': SNAPSHOT_FORMAT_VERSION, 'scope': 'trace',
        'current': current,
        'nodes': [deepcopy(nodes[node_id]) for node_id in sorted(node_ids)],
        'cells': [cells[cell_id] for cell_id in sorted(cells)],
        'edges': sorted(edges.values(), key=lambda edge: json.dumps(edge, sort_keys=True)),
        'paths': projected_paths,
    }


def require_trace_format(graph):
    if graph.get('format_version') != SNAPSHOT_FORMAT_VERSION or graph.get('scope') != 'trace':
        raise ValueError('Expected trace snapshot format 2; record, review and approve new baselines')
