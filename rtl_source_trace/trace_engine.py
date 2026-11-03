"""Directional traversal over the shared RTL operation graph."""
from collections import deque


def trace(index, selection, direction='forward', *, depth=1, occurrence_only=False,
          include_control=True, include_events=False):
    if direction not in {'forward', 'backward'}:
        raise ValueError('Direction must be forward or backward')
    if not isinstance(depth, int) or depth < 1:
        raise ValueError('Depth must be a positive integer')
    sid = selection['symbol']
    if sid not in index.symbols: raise ValueError(f'Unknown symbol: {sid}')
    eligible = [e for e in index.edges if (include_control or e['kind'] not in {'control', 'selector'})
                and (include_events or e['kind'] != 'event')]
    outgoing, incoming = {}, {}
    for edge in eligible:
        outgoing.setdefault(edge['source'], []).append(edge)
        incoming.setdefault(edge['target'], []).append(edge)
    adjacency = outgoing if direction == 'forward' else incoming
    other = 'target' if direction == 'forward' else 'source'
    root_ops = {o['operation'] for o in selection.get('occurrences', []) if o['operation']}
    pending = deque([(sid, 0)])
    seen = {sid}
    edges, endpoints, nodes = [], [], {sid}
    while pending:
        current, level = pending.popleft()
        if level >= depth: continue
        for entry in adjacency.get(current, []):
            op = entry[other]
            if current == sid and level == 0 and occurrence_only and root_ops and op not in root_ops:
                continue
            nodes.add(op)
            if entry not in edges: edges.append(entry)
            for exit_edge in adjacency.get(op, []):
                target = exit_edge[other]
                nodes.add(target)
                if exit_edge not in edges: edges.append(exit_edge)
                result = dict(symbol=target, operation=op, kind=entry['kind'] if direction == 'forward' else exit_edge['kind'],
                              depth=level + 1, source=index.symbols.get(target, {}).get('source'),
                              operation_source=index.operations[op].get('source'))
                if result not in endpoints: endpoints.append(result)
                if target not in seen:
                    seen.add(target)
                    pending.append((target, level + 1))
    return dict(selection=selection, direction=direction, depth=depth,
                occurrence_only=occurrence_only, nodes=sorted(nodes), edges=edges,
                endpoints=endpoints, diagnostics=index.diagnostics,
                semantics='Conservative whole-symbol RTL dependencies; not simulation or exact bit influence')
