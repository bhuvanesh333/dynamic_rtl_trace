from dataclasses import dataclass, field
from typing import Literal


Direction = Literal["input", "output", "inout"]


@dataclass
class SourceLocation:
    file: str
    start_line: int
    start_column: int | None = None
    end_line: int | None = None
    end_column: int | None = None


@dataclass
class Signal:
    id: str
    name: str
    hierarchy: str
    module_type: str
    direction: Direction | None
    bit_keys: list[str]
    hidden: bool
    bit_indices: list[int] = field(default_factory=list)
    constant_value: str | None = None


@dataclass
class CellPin:
    id: str
    name: str
    direction: Direction
    bit_keys: list[str]


@dataclass
class Cell:
    id: str
    name: str
    cell_type: str
    hierarchy: str
    pins: dict[str, CellPin]
    source: SourceLocation | None = None
    is_sequential: bool = False
    is_transparent: bool = False
    is_submodule: bool = False


@dataclass(frozen=True)
class GraphEdge:
    source: str
    target: str
    kind: str
    through_cell: str | None = None
    sequential: bool = False
    bit_pairs: frozenset[tuple[int, int]] = field(default_factory=frozenset)
    direction: str = "backward"


@dataclass
class NetlistModel:
    signals: dict[str, Signal] = field(default_factory=dict)
    cells: dict[str, Cell] = field(default_factory=dict)


@dataclass
class ModuleInstance:
    id: str                       # "alu_unit.h_abc_1"
    name: str                     # "h_abc_1"
    module_type: str              # "abc$alu_unit.h_abc_1"
    rtl_module_name: str          # "abc"
    source_file: str | None = None
    parent_id: str | None = None
    child_ids: list[str] = field(default_factory=list)
    source_line: int | None = None  # Module definition line in source_file.

@dataclass
class HierarchyModel:
    top_ids: list[str] = field(default_factory=list)
    instances: dict[str, ModuleInstance] = field(default_factory=dict)
    # RTL module name -> matching instance paths.
    instances_by_rtl_name: dict[str, list[str]] = field(default_factory=dict)
