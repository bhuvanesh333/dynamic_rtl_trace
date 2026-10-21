"""Signal-level graph with bit-specific edges and expansion state."""
from collections import deque
from dataclasses import replace
from rtl_netlist.models import GraphEdge, NetlistModel, Signal


class BFSGraph:
    def __init__(self, root_signal: Signal, root_bits, direction):
        self.root_id = root_signal.id
        self.root_bits = frozenset(root_bits)
        self.direction = direction
        self.model = NetlistModel(signals={root_signal.id: root_signal})
        self.edges = set()
        self.outgoing_edges = {}
        self.expanded = {}  # (signal ID, direction) -> expanded RTL indices
        self.queue = deque([(root_signal.id, self.root_bits, direction)])

    def add_connection(self, source_id, next_signal, cell, bit_pairs, direction):
        pairs = frozenset(bit_pairs)
        if not pairs:
            return
        self.model.signals.setdefault(next_signal.id, next_signal)
        cell_id = cell.id if cell is not None else None
        if cell is not None:
            self.model.cells.setdefault(cell.id, cell)
        # Merge newly discovered bit mappings for the same cell connection.
        outgoing = self.outgoing_edges.setdefault(source_id, set())
        existing = next((e for e in outgoing if e.target == next_signal.id
                         and e.through_cell == cell_id and e.direction == direction), None)
        if existing is not None:
            if pairs.issubset(existing.bit_pairs):
                return
            outgoing.remove(existing)
            self.edges.remove(existing)
            pairs |= existing.bit_pairs
        edge = GraphEdge(source=source_id, target=next_signal.id,
                         kind='through_cell' if cell is not None else 'constant',
                         through_cell=cell_id,
                         sequential=cell.is_sequential if cell is not None else False, bit_pairs=pairs,
                         direction=direction)
        self.edges.add(edge)
        outgoing.add(edge)
        if next_signal.hidden:
            self.queue.append((next_signal.id, frozenset(b for _, b in pairs), direction))

    def connections(self, signal_id, active_bits, direction=None):
        """Return only mappings reachable from this selection, never unrelated bits."""
        active = frozenset(active_bits)
        result = []
        for edge in self.outgoing_edges.get(signal_id, ()):
            if edge.direction != (direction or self.direction):
                continue
            pairs = frozenset((a, b) for a, b in edge.bit_pairs if a in active)
            if pairs:
                result.append(replace(edge, bit_pairs=pairs))
        return sorted(result, key=lambda e: (e.target, e.through_cell or '', sorted(e.bit_pairs)))
