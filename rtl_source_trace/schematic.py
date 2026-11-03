"""Source-linked schematic snapshots for terminal JSON output."""


def schematic(index, result):
    nodes = []
    for nid in result['nodes']:
        data = index.symbols.get(nid) or index.operations[nid]
        nodes.append(dict(data, node_type='signal' if nid in index.symbols else 'operation',
                          selected=nid == result['selection']['symbol']))
    return dict(nodes=nodes, edges=result['edges'], selection=result['selection'],
                diagnostics=result['diagnostics'])

