"""Small records returned by the disk-backed RTL semantic indexes."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SourceLocation:
    file: str | None
    line: int | None
    column: int | None
    end_line: int | None = None
    end_column: int | None = None


@dataclass(frozen=True)
class InstanceInfo:
    path: str
    parent: str | None
    module_name: str | None
    ast_node_id: int


@dataclass(frozen=True)
class SignalInfo:
    id: int
    instance_path: str
    scope: str
    name: str
    declaration_id: str
    type: str | None
    direction: str | None
    source: SourceLocation
    ast_node_id: int


@dataclass(frozen=True)
class DependencyInfo:
    source_id: int
    target_id: int
    role: str
    assignment_id: int


@dataclass(frozen=True)
class SourceSelection:
    """One elaborated symbol at a cursor, with statically known RTL indices."""
    signal: SignalInfo
    node_id: int
    bits: frozenset[int] | None = None
    note: str | None = None


def source_location(node):
    """Preserve export paths; resolving them requires the compilation directory."""
    return SourceLocation(
        node.get("source_file_start", node.get("source_file")),
        node.get("source_line_start", node.get("source_line")),
        node.get("source_column_start", node.get("source_column")),
        node.get("source_line_end"), node.get("source_column_end"),
    )
