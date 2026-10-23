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


@dataclass(frozen=True, slots=True)
class TraceSelection:
    """What to trace: a whole signal, or a nonempty set of its RTL bits.

    This is only a value; TraceEngine performs the actual traversal.
    Signal mode discovers connections without calculating bit mappings.
    """

    signal_id: str
    mode: Literal["signal", "bit"] = "signal"
    bits: frozenset[int] = field(default_factory=frozenset)

    def __post_init__(self):
        if not isinstance(self.signal_id, str) or not self.signal_id:
            raise ValueError("signal_id must be a nonempty string")
        if self.mode not in {"signal", "bit"}:
            raise ValueError("mode must be 'signal' or 'bit'")
        if self.bits is None:
            raise ValueError("Use explicit bit indices or TraceSelection.all_bits(signal)")
        object.__setattr__(self, "bits", frozenset(self.bits))
        if any(type(bit) is not int for bit in self.bits):
            raise ValueError("Selected RTL indices must be integers")
        if self.mode == "signal" and self.bits:
            raise ValueError("Signal mode cannot contain selected bits")
        if self.mode == "bit" and not self.bits:
            raise ValueError("Bit mode requires at least one selected bit")

    @classmethod
    def all_bits(cls, signal: Signal):
        return cls(signal.id, mode="bit", bits=frozenset(signal.bit_indices))

    @classmethod
    def for_range(cls, signal: Signal, high: int, low: int):
        if type(high) is not int or type(low) is not int:
            raise ValueError("A bit range requires two integer RTL indices")
        lower, upper = sorted((high, low))
        available = signal.bit_indices
        if not available or lower < min(available) or upper > max(available):
            raise ValueError(f"Range {(high, low)} outside signal '{signal.id}'")
        return cls(signal.id, mode="bit", bits=frozenset(
            bit for bit in available if lower <= bit <= upper))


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


@dataclass(frozen=True, slots=True)
class BFSNode:
    """Lightweight graph node referencing a centralized Signal."""
    signal_id: str


@dataclass(frozen=True, slots=True)
class GraphEdge:
    """Signal topology only. Cell details and bit refinements have separate owners."""
    source: str
    target: str
    kind: str
    through_cell: str | None = None
    direction: str = "backward"

    def target_selection(self) -> TraceSelection:
        return TraceSelection(self.target)


@dataclass(frozen=True, slots=True)
class BitConnection:
    """A selection-specific view referencing an existing topology edge."""
    edge: GraphEdge
    bit_pairs: frozenset[tuple[int, int]]

    def target_selection(self) -> TraceSelection:
        return TraceSelection(self.target, mode="bit", bits=frozenset(b for _, b in self.bit_pairs))

    @property
    def source(self):
        return self.edge.source

    @property
    def target(self):
        return self.edge.target

    @property
    def through_cell(self):
        return self.edge.through_cell

    @property
    def direction(self):
        return self.edge.direction

    @property
    def kind(self):
        return self.edge.kind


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
