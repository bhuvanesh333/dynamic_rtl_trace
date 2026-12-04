"""Ordered schematic suites and assertions independent of CLI implementation."""

SUITES = tuple(f'{view}_{mode}_{direction}'
               for view in ('structural', 'gate')
               for mode in ('signal', 'bit')
               for direction in ('forward', 'backward')) + ('transitions', 'recovery')


def validate_metadata(case):
    suite = case.get('suite')
    if suite is not None and suite not in SUITES:
        raise ValueError(f'Unknown suite {suite!r}; choose from {", ".join(SUITES)}')
    if suite and any('arguments' in step for step in case.get('steps', [])):
        raise ValueError('Categorized cases require one session with case-level arguments only')
    for owner in [case, *case.get('steps', [])]:
        ids = owner.get('coverage_ids', [])
        if not isinstance(ids, list) or any(not isinstance(i, str) or not i.strip() for i in ids):
            raise ValueError('coverage_ids must be a list of nonempty strings')
        state = owner.get('expected_state', {})
        if not isinstance(state, dict) or set(state) - {'signal', 'mode', 'bits', 'direction'}:
            raise ValueError('expected_state supports signal, mode, bits and direction')
        views = owner.get('expected_cell_views', {})
        if not isinstance(views, dict) or any(
                not isinstance(k, str) or not k or v not in ('gate', 'structural')
                for k, v in views.items()):
            raise ValueError('expected_cell_views must map cell IDs to gate or structural')


def validate_cell_views(views):
    if not isinstance(views, list):
        raise ValueError('cell_views must be a list')
    ids = set()
    for number, cell in enumerate(views, 1):
        if (not isinstance(cell, dict) or cell.get('number') != number
                or not isinstance(cell.get('id'), str) or not cell['id']
                or not isinstance(cell.get('cell_type'), str)
                or cell.get('view') not in ('gate', 'structural') or cell['id'] in ids):
            raise ValueError('Invalid or duplicate numbered cell view')
        ids.add(cell['id'])


def validate_suite_prompt(case, graph, views):
    """Check every prompt, including intermediate commands and initial state."""
    validate_alias_paths(graph)
    suite = case.get('suite', '')
    if suite in SUITES[:8]:
        view, mode, direction = suite.split('_')
        if graph['current']['mode'] != mode or graph['current']['direction'] != direction:
            raise ValueError(f'{suite}: unexpected mode/direction: {graph["current"]}')
        if view == 'structural' and any(cell['view'] == 'gate' for cell in views):
            raise ValueError(f'{suite}: expanded cells belong in a gate or transition suite')


def validate_alias_paths(graph):
    """Reject alias-only cycles independently of recorded expectations."""
    current = graph['current']
    for path in graph['paths']:
        selection = (current['signal'], tuple(sorted(current['bits'])))
        aliases = {selection}
        for edge in path['edges']:
            bits = (tuple(sorted({b for _, b in edge['bit_pairs']}))
                    if current['mode'] == 'bit' else ())
            selection = (edge['target'], bits)
            if edge['kind'] == 'alias':
                if selection in aliases:
                    raise ValueError('Alias-only cycle is not a hardware connection path')
                aliases.add(selection)
            else:
                aliases = {selection}


def validate_checkpoint(case, step, graph, views):
    validate_cell_views(views)
    validate_suite_prompt(case, graph, views)
    if case.get('suite', '').startswith('gate_') and not any(c['view'] == 'gate' for c in views):
        raise ValueError('Gate suite checkpoints require an expanded cell; expand during the first step')
    for owner in (case, step):
        for key, expected in owner.get('expected_state', {}).items():
            if graph['current'].get(key) != expected:
                raise ValueError(f'Expected current {key}={expected!r}, got {graph["current"].get(key)!r}')
        actual = {cell['id']: cell['view'] for cell in views}
        for cell_id, expected in owner.get('expected_cell_views', {}).items():
            if actual.get(cell_id) != expected:
                raise ValueError(f'Expected cell {cell_id} in {expected} view, got {actual.get(cell_id)!r}')
