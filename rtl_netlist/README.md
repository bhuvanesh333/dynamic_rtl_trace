# Signal graph tracing

Each module-instance signal has one graph node, identified by its full instance
path and signal name (for example `alu_unit.h_abc_1.z1`). Selecting a range never
creates extra nodes or changes that identity.

```python
with NetlistJsonParser.from_file(netlist_path) as parser:
    graph = parser.start(
        instance_name="alu_unit.h_abc_1",
        signal_name="z1",
        direction="backward",
        bit_range=(3, 0),  # None: full signal; (2, 2): one bit
    )
    paths = parser.connection_paths(
        graph, graph.root_id, graph.root_bits, "backward"
    )
```

- `graph.root_id` is the single root signal ID.
- `graph.root_bits` contains the selected RTL bit indices.
- `graph.model.signals` stores complete signal definitions, including RTL indices
  and instance-qualified netlist wire IDs. `search_signal()` returns a complete
  definition; `select_bits(signal, bit_range)` resolves a selection separately.
- Each `GraphEdge.bit_pairs` contains `(source RTL index, target RTL index)` pairs
  in traversal direction. Forward and backward edges are distinguished by
  `edge.direction`. Connections through different cells remain separate edges;
  repeated expansion through the same cell merges newly discovered mappings.
- Shared signals reuse one node. Expansion tracks bits per signal and direction,
  so visiting one bit does not incorrectly mark the entire signal expanded.
- `graph.connections(signal_id, active_bits, direction)` returns edges filtered
  to the current bit selection. Use this rather than following every edge from a
  shared node.
- `connection_paths()` returns `(edge_path, (endpoint_signal_id, endpoint_bits))`
  entries. Navigation/history must preserve both the signal ID and selected bits.
- Root and hidden-signal expansion stops at visible signals. Selecting a visible
  endpoint expands its selected bits further. Step-by-step navigation can expose
  hidden endpoints. Cyclic hidden paths terminate using signal-and-bit state.

The command-line navigator supports numbered connections, `b` (back), `r` (return
to the original root selection), and `q` (quit). Trace settings remain in
`main.py`. Bit mappings appear in the path log. There is no multi-root bit menu.

## Dependency limits

Mappings describe structural dependencies, not simulated values. Supported
matching-width bitwise/buffer/mux data lanes and register D/Q lanes use lane
mapping. Control pins and unsupported cells conservatively include possible
dependencies; individual edge bit pairs do not imply exact Boolean influence for
all cell types. Constants appear as terminal endpoints (`1'b0`, `1'b1`, `1'bx`, `1'bz`)
for direct assignments, dependent cell pins, and hierarchy ties. Endpoints are
scoped to their signal bit or cell-pin occurrence; equal literal values are never
treated as shared wire connections. Selecting a constant endpoint ends that branch. Parent/child boundaries map by port position and
retain the distinct RTL index numbering on each side.

## Verification

Run `python -m unittest discover -s testing -p test_*.py`.
Tests cover one root for full/range/single-bit traces, shared nodes, separate
cell edges, incremental bit expansion, offsets/ascending declarations,
forward/backward traversal, hierarchy and multiple instances, constants,
hidden paths/cycles, visible endpoints, CLI back/root navigation, sequential
metadata, conservative dependencies, and disk-backed/cache-loaded equivalence.
