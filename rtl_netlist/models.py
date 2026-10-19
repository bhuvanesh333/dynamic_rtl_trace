from collections import defaultdict
from dataclasses import dataclass, field
from typing import Literal


Direction = Literal["input", "output", "inout"]
BitValue = int | str  # number | '0' | '1' | 'x' | 'z'


@dataclass
class SourceLocation:
    file: str
    start_line: int
    start_column: int | None = None
    end_line: int | None = None
    end_column: int | None = None


@dataclass
class NetBit:
    key: str
    yosys_bit_id: BitValue
    signal_id: str | None = None


@dataclass
class Signal:
    id: str
    name: str
    hierarchy: str
    module_type: str
    direction: Direction | None
    bit_keys: list[str]
    hidden: bool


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


@dataclass
class NetlistModel:
    signals: dict[str, Signal] = field(default_factory=dict)
    cells: dict[str, Cell] = field(default_factory=dict)
    bits: dict[str, NetBit] = field(default_factory=dict)


@dataclass
class BFSNode:
    signal_id: str
    depth: int = 0
    parent_id: str | None = None