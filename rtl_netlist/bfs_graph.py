
from dataclasses import replace
from collections import deque
from rtl_netlist.models import BFSNode, GraphEdge, NetlistModel, Signal


class BFSGraph:
    def __init__(self, root_signal: Signal, split_bits=False):
        self.split_bits = split_bits
        roots = self._bit_signals(root_signal) if split_bits else [root_signal]
        self.root_ids = [signal.id for signal in roots]
        self.nodes = {
            signal.id: BFSNode(signal_id=signal.id) for signal in roots
        }
        self.model = NetlistModel()
        self.model.signals = {signal.id: signal for signal in roots}
        self.edges = set()
        self.outgoing_edges = {}
        self.expanded = set()
        self.queue = deque(self.root_ids)

    @staticmethod
    def _bit_signals(signal):
        return [replace(signal,
                        id=f"{signal.hierarchy}.{signal.name}[{index}]",
                        bit_keys=[key], bit_indices=[index])
                for key, index in zip(signal.bit_keys, signal.bit_indices)]

    def add_connection(self, source_id, next_signal, cell):
        targets = self._bit_signals(next_signal) if self.split_bits else [next_signal]
        for target in targets:
            self._add_connection(source_id, target, cell)

    def _add_connection(self, source_id, next_signal, cell):
        if cell.id not in self.model.cells:
            self.model.cells[cell.id] = cell

        edge = GraphEdge(
                source=source_id,
                target=next_signal.id,
                kind="through_cell",
                through_cell=cell.id,
                sequential=cell.is_sequential,
        )
        if edge not in self.edges:
            self.edges.add(edge)
            self.outgoing_edges.setdefault(source_id, set()).add(edge)

        # Save all connections, but queue each signal only once.
        if next_signal.id not in self.nodes:
            self.nodes[next_signal.id] = BFSNode(
                signal_id=next_signal.id,
                depth=self.nodes[source_id].depth + 1,
                parent_id=source_id,
            )
            self.model.signals[next_signal.id] = next_signal
            # Visible signals are saved as endpoints; only hidden signals expand.
            if next_signal.hidden:
                self.queue.append(next_signal.id)
