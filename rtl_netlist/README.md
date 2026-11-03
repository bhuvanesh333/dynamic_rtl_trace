# Signal exploration and on-demand bit refinement

## RTL source tracing versus netlist tracing

This package and `main.py` remain the Yosys structural netlist backend.
The independent [Slang RTL source backend](../rtl_source_trace/README.md)
supports file/line/column selection, interactive CLI driver/load tracing,
and source-linked schematic JSON in the terminal. Run it with `python -m rtl_source_trace`.
See the [complete source CLI command reference](../rtl_source_trace/README.md#complete-cli-command-reference)
for all source-backend startup options, interactive commands and examples.
The source dependency graph is separate from the synthesized netlist graph;
no verified cross-mapping between the two backends is currently provided.

## Inspect the Slang AST

Use the standalone [AST export runner](../pyslang/README.md) to export
`ast_source.json` with source file, line, column, and expression ranges.
It reuses an existing `sources.f` and does not change the synthesis pipeline.

## CLI display views

Use `--view paths` (the default) for numbered connection paths, or `--view graph`
to print graph JSON after each navigation step. The same option is available as
`"view": "graph"` in the JSON config. Navigation commands work in either view;
in graph view, select a connection using its `paths[].number`.

Graph output includes sorted accumulated `nodes` (including hidden flags),
`edges` (cell IDs, cell types, directions, and cached bit mappings), and separate
current-selection `paths`. Cached topology and bit pairs may include previous
selections. The `paths` field describes the current trace to the next visible
endpoints, including intermediate hidden signals. Bit-mode path edges contain
the current selection's `bit_pairs`; whole-signal paths do not calculate them.
Edge source and target follow traversal order, including backward traces.
This view prints the graph discovered so far, rather than the entire netlist.

The display methods are `print_paths()` and `print_graph()` in
`rtl_netlist.cli.navigator`. `graph_snapshot()` returns the same structured
dictionary without printing, for node/edge assertions in API-based tests.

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

## Beginner guide: what to understand first

Read the files in the order below. The aim is to understand one trace from
selection to result before studying loading and cache details.

### 1. Understand the purpose

This tool follows structural connections in an RTL netlist.

```text
a ----> AND gate ----> z
b ----> /
```

- Backward from `z`: find the signals feeding it (`a` and `b`).
- Forward from `a`: find the signals it feeds (`z`).
- Whole-signal mode: discover signal connections without calculating bit pairs.
- Bit mode: calculate connections for specific RTL indices, such as `z[2]`.

### 2. Read the shared data: models.py

Open [models.py](models.py). Start with these classes:

| Class | Question it answers |
| --- | --- |
| `Signal` | What signal is this, and which RTL bits belong to it? |
| `TraceSelection` | Which signal or bits do I want to trace now? |
| `GraphEdge` | Which two signals are connected, through which cell and direction? |
| `BitConnection` | Which source bits map to which target bits on an edge? |
| `NetlistModel` | Where are the discovered signal and cell details stored? |

`TraceSelection` is a request value. It does not execute tracing.
`TraceEngine` processes the request; `BFSGraph` stores connections and caches.

### 3. Read the public entry point: netlist_json_parser.py

Open [netlist_json_parser.py](netlist_json_parser.py). Follow only these methods
on the first pass:

1. `from_file()` prepares the disk-backed netlist module store.
2. `__init__()` creates the hierarchy index and trace engine.
3. `start_trace()` asks the engine to create and initially expand a graph.
4. `trace()` asks the engine for paths from the current selection.

This file coordinates the components. The tracing algorithm lives in the engine.
Read the compatibility adapters (`start`, `refine`, `connection_paths`, etc.)
after understanding the main API above.

### 4. Read the algorithm: tracing/trace_engine.py

Open [trace_engine.py](tracing/trace_engine.py) in this order:

1. `start_trace()` resolves the selected signal and creates the graph.
2. `trace()` collects paths to the next visible endpoints.
3. `expand()` decides which work is missing from the cache.
4. `_discover_signal()` discovers whole-signal connections.
5. `_refine_bits()` calculates mappings for previously unexpanded bits.
6. `_drain_queue()` expands queued hidden signals automatically.

Visible signals become navigation choices. Hidden intermediate signals are
followed automatically. `step_by_step=True` also exposes hidden endpoints.

Hidden traversal uses breadth-first search with one shortest prefix per exact
`TraceSelection` (signal, mode, and selected bits). Every terminal connection
still has a navigation path, including parallel terminal edges; alternative
routes into the same hidden selection stay in the accumulated graph instead
of multiplying the displayed paths. Cycles that close onto a prefix ancestor
and hidden dead ends remain navigation choices. Bit subsets are separate states,
so reaching a hidden signal with bit 0 never suppresses a route carrying bit 1.

Path ordering can change when hidden routes reconverge: shortest prefixes are
chosen deterministically rather than enumerating every possible route. This
bounds repeated traversal by reachable selections and their connections, rather
than the potentially exponential number of hidden-route combinations.

### 5. Read the stored state: tracing/bfs_graph.py

Open [bfs_graph.py](tracing/bfs_graph.py). Focus on:

- `register_signal()`: keep one graph node per signal ID.
- `connect_signal()` / `connect_bits()`: store connections and queue hidden work.
- `connections()`: return whole-signal edges or mappings filtered to selected bits.
- `signal_expanded` / `bit_expanded`: remember completed work by signal and direction.

Selecting a new bit calculates missing work. Selecting an already traced bit
reuses cached mappings. Changing mode keeps the graph and its caches.

### 6. Read how connections are matched: tracing/connectivity.py

Open [connectivity.py](tracing/connectivity.py) once the engine flow is clear.
Follow the helpers called by `_discover_signal()` and `_refine_bits()`.
They match wires, map port positions across hierarchy boundaries, identify cells,
and calculate supported bit dependencies.

### 7. Read signal lookup, then file loading

1. [hierarchy_index.py](loading/hierarchy_index.py): understand module instances,
   instance-qualified signal IDs, and signal lookup.
2. [ijson_loader.py](loading/ijson_loader.py): understand streamed JSON loading,
   disk cache, and the bounded module cache.

The hierarchy index answers **where the signal belongs**. The loader answers
**how module data is read and cached**.

### 8. Read the application and interactive navigation

1. [main.py](../main.py): configuration, parser creation, root selection and startup.
2. [navigator.py](cli/navigator.py): display paths, select endpoints, change bits,
   and restore history with back/root commands.
3. [traversal_metrics.py](cli/traversal_metrics.py): measure traversal time and
   newly created graph objects.

### 9. Use tests as worked examples

Read [test_signal_graph.py](../testing/test_signal_graph.py), starting with
`parser_for()` and `example()` for small netlists. Then read
`test_trace_switches_modes_and_reuses_cached_mappings()` to see signal mode,
bit mode and cache reuse together. Other cases cover hierarchy, constants,
hidden paths, cycles and navigation.

## Follow one complete trace

```python
from rtl_netlist import NetlistJsonParser, TraceSelection

with NetlistJsonParser.from_file("netlist.json") as parser:
    selection = TraceSelection("top.z")
    graph = parser.start_trace(selection, "backward")
    paths = parser.trace(graph, selection)

    for edge_path, endpoint in paths:
        print(endpoint.signal_id, len(edge_path))

    # Request one bit on the same graph.
    bit2 = TraceSelection("top.z", mode="bit", bits={2})
    bit_paths = parser.trace(graph, bit2)
```

Replace the file path and signal ID with values from your netlist; the bit
selection also requires bit 2 to exist on that signal.

```text
TraceSelection("top.z")
    -> parser.start_trace(): resolve root, create graph, expand initial work
    -> parser.trace(): expand missing work and follow hidden connections
    -> [(edge_path, endpoint_selection), ...]
    -> select an endpoint and call parser.trace() again to continue
```

Each result has two parts: `edge_path` is the sequence of connections followed;
`endpoint_selection` is the signal or bits reached. To continue one branch:

```python
# Inside the parser context above, after obtaining paths:
if paths:
    edge_path, endpoint = paths[0]
    next_paths = parser.trace(graph, endpoint)
```

Use `trace()` for either mode. `explore_signal()` and `trace_bits()` are also
available when the caller wants to require one specific mode.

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

### Changing trace direction interactively

Enter `forward` or `backward` at any navigation prompt to trace from the current
selection in that direction. The signal, mode, selected bits, accumulated graph,
and cached mappings are preserved. Connections are recalculated for the active
direction. `b` returns to the previous selection and `r` returns to the original
root; both keep the active direction. Direction switches do not add a history entry.

Example: start at `a` forward, select `1` to reach `y`, enter `backward`, then select
an input branch. At that input, enter `forward` to trace back toward `y`.

### Selecting the synthesis top

Use `--top axi_xbar_top` or `yosys.top` in the regular config to select the
elaboration top. Test-case configs use `arguments.top`. `--module` continues to
select the instance/module to trace; it can be a module below the synthesis top.
When `top` is omitted, automatic top detection remains enabled. The AXI crossbar
config selects `axi_xbar_top` and requires `axi/src/axi_intf.sv`, restored from the
official pulp-platform AXI source (see `axi/UPSTREAM_INTERFACE.md` in that design).
