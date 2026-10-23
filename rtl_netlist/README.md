# Signal exploration and on-demand bit refinement

Explore signal connectivity first, then trace explicit bits at any reached
signal. Signal exploration never calculates RTL bit pairs.

```python
from rtl_netlist import NetlistJsonParser, TraceSelection

with NetlistJsonParser.from_file(netlist_path) as parser:
    root = TraceSelection("alu_unit.z1")
    graph = parser.start_trace(root, direction="backward")
    paths = parser.trace(graph, root)

    # This may also be a signal reached after several navigation steps.
    bit3 = TraceSelection("alu_unit.z1", mode="bit", bits={3})
    paths = parser.trace(graph, bit3)

    all_bits = TraceSelection.all_bits(graph.signal("alu_unit.z1"))
    paths = parser.trace(graph, all_bits)

    # Keep cached bit work while switching back to signal exploration.
    paths = parser.trace(graph, root)
```

## Read the flow in this order

1. `TraceSelection` says **what** to trace: a signal or selected RTL bits.
2. `parser.start_trace(selection, direction)` creates the graph and expands the root.
3. `parser.trace(graph, selection)` expands uncached work and returns paths to endpoints.
4. Select an endpoint and call `trace()` again to continue.

```text
navigator -> parser.trace() -> TraceEngine.trace()
                                | expand missing signal/bit work
                                | follow hidden connections
                                v
                           [(edge_path, endpoint_selection), ...]
```

Use `trace()` for either mode; callers do not need to choose an operation.
`explore_signal()` and `trace_bits()` remain available when a caller wants to
require a specific mode. Whole-signal exploration does not compute bit pairs;
`all_bits()` explicitly requests that extra work. Expansion caches are kept
when changing modes or going back in navigation.

## Folder structure

```text
rtl_netlist/
    __init__.py             # Public API: NetlistJsonParser, TraceSelection
    models.py               # Shared data classes
    netlist_json_parser.py   # Coordinates loading and tracing
    loading/
        ijson_loader.py     # Streaming JSON and disk cache
        hierarchy_index.py  # Instance hierarchy and signal lookup
    tracing/
        trace_engine.py     # Traversal and bit refinement
        connectivity.py     # Wire, cell and port matching
        bfs_graph.py        # Graph and expansion caches
    cli/
        navigator.py        # Interactive commands and history
        traversal_metrics.py # Operation measurements
```

Start with `models.py`, then `netlist_json_parser.py`, then
`tracing/trace_engine.py`. The CLI uses the parser; tracing uses shared models
and the loading index. Loading does not depend on the CLI or tracing.

Application callers can use `from rtl_netlist import NetlistJsonParser,
TraceSelection`. Internal modules now use the categorized paths below; update
any external imports of moved modules to match these paths.

## Components

| Component | Owns |
| --- | --- |
| `netlist_json_parser.py` / `NetlistJsonParser` | Loading/lifecycle and entry-point methods |
| `loading/hierarchy_index.py` / `HierarchyIndex` | Module instances, signal/source lookup and relative path resolution |
| `tracing/trace_engine.py` / `TraceEngine` | Signal exploration, bit refinement and path traversal |
| `tracing/connectivity.py` / `Connectivity` | Shared wire matching, port links, cell lookup and constant identities |
| `tracing/bfs_graph.py` / `BFSGraph` | Topology, centralized signal/cell model and refinement caches |
| `cli/navigator.py` | Commands, selection history, display and log-only reporting |

`NetlistJsonParser` delegates to one hierarchy index and one trace engine; they
share the module store. No instance/hierarchy data is copied between components.

## Explicit selections

`TraceSelection` is a frozen, slotted value containing `signal_id`, `mode`, and
`bits`. Signal mode requires an empty bit set; bit mode requires a nonempty set
of integer RTL indices. Invalid combinations fail immediately.

- `TraceSelection("alu_unit.z1")` selects a whole signal for exploration.
- `TraceSelection("alu_unit.z1", mode="bit", bits={3})` selects bit 3.
- `TraceSelection.for_range(signal, 3, 0)` resolves an inclusive RTL range.
- `TraceSelection.all_bits(signal)` explicitly selects all available bits.

No tracing or navigation code uses `None` to mean both signal mode and all bits.
Both public operations return `(edge_path, endpoint_selection)` entries; each
endpoint and every navigation-history entry is a `TraceSelection`.

Hidden intermediate signals expand automatically; visible endpoints stop until
selected. `step_by_step=True` exposes hidden endpoints too. Cycles terminate in
both modes, and forward/backward expansion state stays separate.

## Storage and ownership

- `NetlistModel` owns loaded `Signal` and `Cell` details. It is populated lazily.
- `BFSNode` contains only a signal ID. One instance-qualified signal has one
  node across selections. `graph.signal(node_id)` resolves centralized details.
- `GraphEdge` holds signal IDs, kind, direction and an optional cell ID. There
  are no copied cell flags or bit mappings. `graph.is_sequential(edge)` reads
  centralized cell metadata.
- `outgoing_edges` is the only topology store. `graph.edges` is a read-only
  snapshot; refinement reuses the same edge objects.
- `bit_mappings` owns calculated pairs. `graph.connections(selection)` returns
  original edges in signal mode or `BitConnection` views in bit mode. Views
  reference an existing edge and contain only filtered pairs.
- `signal_expanded` and `bit_expanded` track different work. The queue carries
  `(TraceSelection, direction)`. `graph.root_selection` is the original root
  state. No separate root-mode/bit fields or tuple navigation state are stored.
- Repeated bit selections reuse mappings; new selections calculate missing work.
  Conservative signal branches stay available when returning to signal mode.

## Compatibility

The parser retains `start`, `refine`, `expand_signal`, `select_bits`, and
`connection_paths` as adapters for older callers. Only these adapters translate
the old bits-or-None/tuple representation. New code, the navigator and the
benchmark use `start_trace`, `explore_signal`, `trace_bits`, and explicit
`TraceSelection` values. The old `graph.root_id` / `root_bits` attributes are
computed compatibility properties; new code uses `root_selection`.

## Navigator

Run `python main.py yosys=false` to reuse the configured netlist. With
`bit_range=None` in `main.py`, navigation starts in signal mode. Commands:

| Command | Action |
| --- | --- |
| A connection number | Move to the displayed endpoint |
| `bits 3` | Refine bit 3 of the current signal |
| `bits 3:0` | Refine a range of the current signal |
| `bits all` | Refine all bits of the current signal |
| `signal` | Return to signal-level exploration at the current signal |
| `b` | Restore previous signal and mode/bit selection |
| `r` | Restore the original root selection and clear history |
| `q` | Quit |

Trace settings remain in `main.py`. Import `navigate` from
`rtl_netlist.cli.navigator` to use `navigate(parser, graph)` with a parser and graph
created through the API. Bit mappings appear only in bit mode;
signal mode displays cells and signal endpoints.

Every displayed traversal writes a log-only measurement summary containing the
direction, mode, signal, elapsed milliseconds, newly created nodes and topology
edges, new bit-pair count, graph totals, and displayed path count. Newly created
`BFSNode` and `GraphEdge` objects are listed below that summary. Bit refinement
can create mappings with zero new nodes/edges because it reuses topology.
Cached traversal can report zero creations; the graph is not rebuilt.

The first summary includes root graph creation and initial hidden expansion.
Later summaries measure that navigation step's expansion and path discovery,
including requested bit refinement. Timings exclude netlist loading, initial
module selection, console/file reporting, and time waiting for user input.
Metrics collect only operation-local creation events and are discarded after
reporting; they do not take full graph copies or retain traversal history.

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
Run `python testing/trace_mode_benchmark.py Design/adder_4bit/yosys_file/netlist.json`
to measure module-store opening, signal startup, first bit refinement, and cached
refinement separately. Select other inputs with `--instance`, `--signal`,
`--direction`, and `--bit`. Results go to `logs/trace_modes_benchmark_report.json`.
These are wall-clock measurements and include OS caching effects.

Tests cover deferred bit calculation, mode changes and navigation history,
one root for full/range/single-bit traces, shared nodes, separate
cell edges, incremental bit expansion, offsets/ascending declarations,
forward/backward traversal, hierarchy and multiple instances, constants,
hidden paths/cycles, visible endpoints, CLI back/root navigation, sequential
metadata, conservative dependencies, and disk-backed/cache-loaded equivalence.
