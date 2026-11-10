"""Shared AST traversal, symbol-reference and hierarchy path helpers."""
from collections.abc import Mapping, Sequence
import re


def symbol_id(reference):
    """Slang references are '<addr> <name>'; IDs belong to one AST export only."""
    if isinstance(reference, int):
        return str(reference)
    if isinstance(reference, str):
        match = re.match(r"^(\d+)(?:\s|$)", reference)
        if match:
            return match.group(1)
    return None


def children(node):
    if isinstance(node, Mapping):
        for value in node.values():
            if isinstance(value, (Mapping, Sequence)) and not isinstance(value, (str, bytes)):
                yield value
    elif isinstance(node, Sequence) and not isinstance(node, (str, bytes)):
        yield from node


def with_context(nodes, context):
    """Bind context per iterator frame so sibling traversal cannot inherit it."""
    for node in nodes:
        yield node, context


def component(name):
    # Preserve escaped identifiers containing dots as one path component.
    return name if re.fullmatch(r"[A-Za-z_$][\w$]*(?:\[-?\d+\])*", name) else f"\\{name} "


def join_path(prefix, name):
    return f"{prefix}.{component(name)}" if prefix else component(name)


