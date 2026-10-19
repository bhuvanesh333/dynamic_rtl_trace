
from dataclasses import dataclass
from collections import deque
from rtl_netlist.models import BFSNode, GraphEdge, NetlistModel, Signal


class BFSGraph:
    def __init__(self, root_signal: Signal):
        self.root_id = root_signal.id
        self.nodes = {
            root_signal.id: BFSNode(signal_id=root_signal.id)
        }
        self.model = NetlistModel()
        self.model.signals[root_signal.id] = root_signal
        self.edges = set()
        self.expanded = set()
        self.queue = deque([root_signal.id])

    def add_connection(self, source_id, next_signal, cell):
        self.model.cells[cell.id] = cell

        self.edges.add(
            GraphEdge(
                source=source_id,
                target=next_signal.id,
                kind="through_cell",
                through_cell=cell.id,
                sequential=cell.is_sequential,
            )
        )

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
