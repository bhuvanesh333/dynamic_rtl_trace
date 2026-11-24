"""Cursor selections on declarations, references and constant packed selects."""
from collections.abc import Mapping
import re

from rtl_trace.models import SourceSelection, source_location


def integer_constant(node):
    if not isinstance(node, Mapping):
        return None
    value = node.get('constant', node.get('value') if node.get('kind') == 'IntegerLiteral' else None)
    if type(value) is int:
        return value
    if not isinstance(value, str):
        return None
    value = value.replace('_', '').strip()
    if re.fullmatch(r'[+-]?\d+', value):
        return int(value)
    match = re.fullmatch(r"(-?)(\d+)?'([sS]?)([bBoOdDhH])([0-9a-fA-F]+)", value)
    if not match:
        return None
    sign, width, signed, radix, digits = match.groups()
    try:
        result = int(digits, {'b': 2, 'o': 8, 'd': 10, 'h': 16}[radix.lower()])
    except ValueError:
        return None
    if signed and width and result & (1 << (int(width) - 1)):
        result -= 1 << int(width)
    return -result if sign else result


def contains(location, line, column, name=None):
    if location.line is None or not location.line <= line <= (location.end_line or location.line):
        return False
    if column is None:
        return True
    if line == location.line and location.column is not None and column < location.column:
        return False
    end_column = location.end_column
    if end_column is None and name and (location.end_line or location.line) == location.line:
        end_column = (location.column or 1) + len(name)
    if line == (location.end_line or location.line) and end_column is not None and column >= end_column:
        return False
    return True


def selected_expression(index, node):
    """Only follow the selected value, never confuse a dynamic index with its bus."""
    selects = []
    extent, converted = node, False
    while True:
        parent_id = index.db.execute('SELECT parent FROM nodes WHERE id=?', (node.node_id,)).fetchone()[0]
        if parent_id is None:
            break
        parent = index.node(parent_id)
        kind = parent.get('kind')
        value = parent.get('value', parent.get('operand'))
        if kind not in ('ElementSelect', 'RangeSelect', 'Conversion') or getattr(value, 'node_id', None) != node.node_id:
            break
        if kind != 'Conversion':
            selects.append(parent)
            extent = parent
        else:
            converted = True
        node = parent
    return extent, selects, converted


def selection_bits(signal, selects, converted=False):
    if not selects:
        return None, None
    if converted:
        return None, 'Selection through a conversion: tracing the whole signal; use an explicit RTL bit range to refine it.'
    if len(selects) != 1 or (signal.type or '').count('[') > 1 or '$[' in (signal.type or ''):
        return None, 'Nested or multidimensional selection: tracing the whole signal; select a preserved scalar/packed symbol for exact bit tracing.'
    node = selects[0]
    if node['kind'] == 'ElementSelect':
        value = integer_constant(node.get('selector'))
        if value is not None:
            return frozenset([value]), None
    else:
        left, right = integer_constant(node.get('left')), integer_constant(node.get('right'))
        kind = node.get('selectionKind', 'Simple')
        if left is not None and right is not None:
            if kind == 'IndexedUp' and right > 0:
                return frozenset(range(left, left + right)), None
            if kind == 'IndexedDown' and right > 0:
                return frozenset(range(left - right + 1, left + 1)), None
            if kind == 'Simple':
                return frozenset(range(min(left, right), max(left, right) + 1)), None
    return None, 'Dynamic or unsupported selection: tracing the whole signal; use an explicit bit range to refine it.'


def source_selections(query, filename, line, *, column=None, module=None, instance=None, scope=None):
    requested = query.path_key(filename)
    matches = []
    for signal_id, node_id, file, *_ in query.index.source_occurrences(line):
        if query.path_key(file, exported=True) != requested:
            continue
        signal = query.index.signal(signal_id)
        try:
            query.check_selection(signal, module=module, instance=instance, scope=scope)
        except ValueError:
            continue
        node = query.index.node(node_id)
        expression, selects, converted = selected_expression(query.index, node)
        direct = contains(source_location(node), line, column, signal.name)
        if not direct and (not selects or not contains(source_location(expression), line, column)):
            continue
        bits, note = selection_bits(signal, selects, converted)
        matches.append((not direct, SourceSelection(signal, node_id, bits, note)))
    # A cursor on the variable i in a[i] selects i, not the encompassing bus a.
    if any(not expanded for expanded, _ in matches):
        matches = [(expanded, match) for expanded, match in matches if not expanded]
    seen = set()
    for _, match in matches:
        key = (match.signal.id, match.bits, match.node_id)
        if key not in seen:
            seen.add(key)
            yield match
