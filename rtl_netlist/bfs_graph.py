"""Incremental signal topology with separately cached, on-demand bit mappings."""
from collections import deque
from contextlib import contextmanager
from rtl_netlist.models import BFSNode, BitConnection, GraphEdge, NetlistModel, Signal, TraceSelection


class BFSGraph:
    def __init__(self, root_signal: Signal, selection: TraceSelection, direction, *, observer=None):
        if selection.signal_id != root_signal.id:
            raise ValueError("Root selection must refer to the root signal")
        self.root_selection = selection
        self.direction = direction
        self.model = NetlistModel()
        self.nodes = {}
        self._observer = observer
        self.register_signal(root_signal)
        self._observer = None
        # One owner for each topology edge, indexed for direct merging/lookup.
        self.outgoing_edges = {}
        self.bit_mappings = {}
        self.signal_expanded = set()
        self.bit_expanded = {}
        self.queue = deque([(selection, direction)])

    def register_signal(self, signal):
        if signal.id not in self.nodes:
            self.model.signals[signal.id] = signal
            self.nodes[signal.id] = BFSNode(signal_id=signal.id)
            if self._observer is not None:
                self._observer.node_created(self.nodes[signal.id])

    @contextmanager
    def observe(self, observer):
        """Collect only changes made by this operation, without graph snapshots."""
        previous = self._observer
        self._observer = observer
        try:
            yield
        finally:
            self._observer = previous

    @property
    def mode(self):
        """Mode of the original root selection; navigation stores its own selection."""
        return self.root_selection.mode

    @property
    def root_id(self):
        return self.root_selection.signal_id

    @property
    def root_bits(self):
        """Compatibility view; new callers should use root_selection."""
        return self.root_selection.bits if self.mode == "bit" else None

    @property
    def edges(self):
        """Read-only snapshot; topology is stored only in outgoing_edges."""
        return frozenset(edge for outgoing in self.outgoing_edges.values() for edge in outgoing.values())

    def _edge(self, source_id, next_signal, cell, direction, kind):
        self.register_signal(next_signal)
        cell_id = cell.id if cell is not None else None
        if cell is not None:
            self.model.cells.setdefault(cell_id, cell)
        kind = kind or ("through_cell" if cell_id else "constant")
        outgoing = self.outgoing_edges.setdefault(source_id, {})
        key = (next_signal.id, cell_id, direction, kind)
        edge = outgoing.get(key)
        if edge is None:
            edge = GraphEdge(source_id, next_signal.id, kind, cell_id, direction)
            outgoing[key] = edge
            if self._observer is not None:
                self._observer.edge_created(edge)
        return edge

    def connect_signal(self, source_id, next_signal, cell, direction, kind=None):
        self._edge(source_id, next_signal, cell, direction, kind)
        if self.signal(next_signal.id).hidden:
            self.queue.append((TraceSelection(next_signal.id), direction))

    def connect_bits(self, source_id, next_signal, cell, bit_pairs, direction, kind=None):
        pairs = frozenset(bit_pairs)
        if not pairs:
            return
        edge = self._edge(source_id, next_signal, cell, direction, kind)
        old = self.bit_mappings.get(edge, frozenset())
        added = pairs - old
        if not added:
            return
        self.bit_mappings[edge] = old | added
        if self._observer is not None:
            self._observer.bits_created(added)
        if self.signal(next_signal.id).hidden:
            selection = TraceSelection(next_signal.id, mode="bit", bits=frozenset(b for _, b in added))
            self.queue.append((selection, direction))

    def signal(self, node_id: str) -> Signal:
        return self.model.signals[self.nodes[node_id].signal_id]

    def is_sequential(self, edge):
        return edge.through_cell is not None and self.model.cells[edge.through_cell].is_sequential

    def connections(self, selection: TraceSelection, direction=None):
        """Return topology or bit-filtered views according to the explicit mode."""
        result = []
        for edge in self.outgoing_edges.get(selection.signal_id, {}).values():
            if edge.direction != (direction or self.direction):
                continue
            if selection.mode == "signal":
                result.append(edge)
            else:
                pairs = frozenset((a, b) for a, b in self.bit_mappings.get(edge, ()) if a in selection.bits)
                if pairs:
                    result.append(BitConnection(edge, pairs))
        return sorted(result, key=lambda e: (e.target, e.through_cell or '', e.kind))
