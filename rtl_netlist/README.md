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

`NetlistJsonParser.from_file()` uses a persistent file cache in `.ijson_cache/`
beside the input netlist. The first open streams modules to individual JSON
files and builds hierarchy metadata in memory; later opens read a single index.
The cache key includes the resolved source path, size, nanosecond modification
and creation times, and cache format version. This is a filesystem signature,
not a content hash. Replacing or changing the input normally creates a new cache.
Old cache generations remain on disk and can be removed when no store uses them.
Only completed, unchanged-source imports are published; failed imports are cleaned
up. Closing a persistent store releases its module LRU but retains disk files.

Use `IjsonModuleStore(path, persistent=False)` for temporary files removed on
close, or `cache_dir=...` to choose another persistent cache location. The module
LRU remains bounded by `cache_size` (module count, not byte size). Hierarchy
metadata is kept in RAM; a large module or hierarchy can still use significant RAM.

Run `python testing/ijson_memory_test.py --import-only` to measure opening and
reopening the cache. Omit `--import-only` to also measure module reads and a
temporary JSON export. Reports include sampled RSS and whether the cache was reused.

Run `python -m unittest discover -s testing -p test_*.py`.
Tests cover one root for full/range/single-bit traces, shared nodes, separate
cell edges, incremental bit expansion, offsets/ascending declarations,
forward/backward traversal, hierarchy and multiple instances, constants,
hidden paths/cycles, visible endpoints, CLI back/root navigation, sequential
metadata, conservative dependencies, and disk-backed/cache-loaded equivalence.
