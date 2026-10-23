"""Short-lived traversal measurements; topology remains owned by BFSGraph."""
from dataclasses import dataclass, field
from time import perf_counter


@dataclass
class TraversalMetrics:
    created_nodes: list = field(default_factory=list)
    created_edges: list = field(default_factory=list)
    new_bit_pairs: int = 0
    seconds: float = 0.0

    def __enter__(self):
        self._started = perf_counter()
        return self

    def __exit__(self, *exc):
        self.seconds += perf_counter() - self._started

    def node_created(self, node):
        self.created_nodes.append(node)

    def edge_created(self, edge):
        self.created_edges.append(edge)

    def bits_created(self, pairs):
        self.new_bit_pairs += len(pairs)
