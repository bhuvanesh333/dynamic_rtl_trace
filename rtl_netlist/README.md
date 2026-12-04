# Signal exploration and on-demand bit refinement

This package and `main.py` provide structural signal tracing from Yosys netlists.

To start from an RTL file/line/column, set top-level `rtl_to_schematic: true`
or pass `--rtl-to-schematic`. The application resolves the original signal using
`rtl_trace`, maps it through `cross_probe/source_to_netlist.py`, and opens this
package's existing navigator at that signal. `rtl_trace.direction` selects the
initial direction. Standalone module/signal selection is unchanged when the
flag is false. See [config details](../data/README.md).

On Windows, `generate_netlist.py` obtains the tool environment by calling the
installed OSS CAD Suite's `environment.bat` through `tool_environment.py`.
The captured environment is cached per suite per Python process and shared with
Slang AST generation. The helper does not alter the parent Python environment.
Standalone executables without the batch file and non-Windows tools inherit the
calling environment. Reusing an existing netlist does not activate the suite.

## CLI path display

The CLI prints numbered connection paths through `print_paths()` in
`rtl_netlist.cli.navigator`. Select a connection number to continue from its
endpoint. Bit-mode paths include the selected lane mappings; whole-signal paths
do not calculate bit pairs. Edge order follows traversal, including backward
traces.

Graph serialization belongs to `testing_env/schematic`, whose test-only launcher
captures readable paths and current trace graphs in `candidate_expected.json`.
The application has no graph display mode or `view` setting. Internal graph
state still supports traversal, history and cached bit refinement.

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

### 9. Use tests as worked examples

Read the [graph test harness](../testing_env/schematic/README.md) and its case definitions
for scripted CLI sessions and approved graph expectations.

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

## Navigator

Run `python main.py --config data/input.json --no-ast --schematic --no-rerun-schematic`
to reuse the configured netlist. Omit `schematic.select.bits` to start in signal mode. Commands:

| Command | Action |
| --- | --- |
| A connection number | Move to the displayed endpoint |
| `cells` | Redisplay the accumulated traversed structural cell list |
| `gates N` | Replace listed cell N with its synthesized gate network |
| `structural N` | Remove cell N's gate network and restore its structural connections |
| `structural all` | Restore all expanded cells |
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

### Reversible gate expansion

Every navigation prompt lists discovered structural cells separately from numbered
connection paths. Use the number in that cell list with `gates N` or
`structural N`. Numbers refer to the currently displayed list. Expanded cells
remain in the list with `[gate]`; other cells show `[structural]`. The list includes
cells discovered during earlier navigation and direction changes in this session.

```text
Traversed cells (use gates N / structural N):
  1. alu_unit:cell:$2 ($and) [structural]

gates 1
# Existing paths now cross generic gates in place of alu_unit:cell:$2.
bits 0
backward
structural 1
```

Expansion uses configured `tools.yosys` (or `--yosys-executable`), with the same
extraction/synthesis helpers as `Demo/gate_level_view.py`. Only the selected cell
and its referenced module definitions are synthesized. Runtime artifacts use a
temporary directory; no DOT, SVG or statistics file is generated. Synthesis errors
and timeouts leave the current graph intact. Inout cells and cells that cannot
be mapped to generic gates remain structural and report the reason. A submodule
containing the trace root cannot be expanded; start from a signal outside it.

Gate wire numbers are mapped into a separate namespace under the selected
instance. Explicit interface buffers connect original pin positions to synthesized
ports, including optimized constants and aliases. Original bus indices stay on
the surrounding structural signals. Other instances of the same module are
unaffected, and multiple cells can be expanded independently. Gates are cells on
signal edges, consistent with the existing graph model. Their internal signals
can be reached with the existing `step_by_step=True` API/navigation option.

Changing a cell's view rebuilds graph topology and bit caches by replaying recorded
trace requests against instance-local module overrides. Collapse removes gate
nodes, cells and edges while restoring structural requests. The original module
store is unchanged. Successful synthesized templates are cached for this graph's
lifetime, so expanding the same cell again does not rerun Yosys. If the current
selection disappears during a view change, navigation returns to the nearest
surviving history entry, or the root.

The public API exposes the same operations:

```python
cells = parser.traversed_cells(graph)
parser.expand_cell(graph, cells[0].id)
paths = parser.trace(graph, selection)
parser.collapse_cell(graph, cells[0].id)
parser.collapse_cell(graph)  # Restore all cells.
```

Focused integration tests use real Yosys, including exhaustive small Boolean
checks for bitwise logic, carry outputs, mux controls, constants, tied pins and
signed unequal-width arithmetic:

```bash
RTL_TEST_YOSYS=/path/to/yosys venv/bin/python -m unittest discover -s tests -v
```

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

Run `python testing_env/schematic/scripts/run_graph_tests.py --all` to compare the scripted
CLI workflows against their approved graph expectations.

### Changing trace direction interactively

Enter `forward` or `backward` at any navigation prompt to trace from the current
selection in that direction. The signal, mode, selected bits, accumulated graph,
and cached mappings are preserved. Connections are recalculated for the active
direction. `b` returns to the previous selection and `r` returns to the original
root; both keep the active direction. Direction switches do not add a history entry.

Example: start at `a` forward, select `1` to reach `y`, enter `backward`, then select
an input branch. At that input, enter `forward` to trace back toward `y`.

### Synthesis top selection

Use `design.top` or CLI `--top MODULE` to select the synthesis root. It is passed
to `read_slang` and `hierarchy -top MODULE`. If omitted from both config and CLI,
Yosys uses `hierarchy -auto-top`. `--module` selects a module/instance for navigation
and does not override elaboration top. Regenerate JSON after changing the top.
