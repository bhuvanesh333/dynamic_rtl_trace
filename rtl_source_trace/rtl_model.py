"""Shared source locations and iterative Slang JSON helpers."""
from pathlib import Path


def walk(value):
    pending = [value]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            yield node
            pending.extend(reversed(list(node.values())))
        elif isinstance(node, list):
            pending.extend(reversed(node))


def address(reference):
    return str(reference).split(' ', 1)[0]


def location(node, base, name=''):
    file = node.get('source_file_start', node.get('source_file'))
    line = node.get('source_line_start', node.get('source_line'))
    column = node.get('source_column_start', node.get('source_column'))
    if not file or not line or not column:
        return None
    path = Path(file.replace('\\', '/'))
    path = (base / path).resolve() if not path.is_absolute() else path.resolve()
    return dict(file=str(path), line=line, column=column,
                end_line=node.get('source_line_end', line),
                end_column=node.get('source_column_end', column + max(1, len(name))))


def contains(loc, file, line, column):
    return (loc and Path(loc['file']) == Path(file).resolve()
            and (loc['line'], loc['column']) <= (line, column)
            < (loc['end_line'], loc['end_column']))
