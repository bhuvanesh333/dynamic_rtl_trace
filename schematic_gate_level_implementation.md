# Schematic cell and gate view implementation plan

Status: proposed implementation; repository inspected on 12 November 2026.
This document describes the current code and the changes to implement. It does
not claim that the proposed commands or views already exist.

## 1. Requested result

Trace from a signal A to a reached signal B.
Show the cells crossed by that trace. In cell view, selecting a cell shows its
details. Switching that cell to gate view replaces its block **in the same trace**
with its internal gates, keeping its surrounding signals and connections.
Switching back restores the cell block.

Illustrative forward trace (names and gate functions depend on the design):

```text
Existing path:
A -> [C1] -> hidden_net -> [C2] -> B

Cell view:
A -> [C1: $add] -> [C2: $mux] -> B
      ^ selectable   ^ selectable

Select C1:
Details: instance, type, parameters, pins, connected signals, traced pin bits

Gate view, C1 expanded in place:
A -> {C1: input pins -> internal gate network -> output pins} -> [C2] -> B

Gate view, all supported cells on the selected path expanded:
A -> {C1 gates} -> {C2 gates} -> B

Return to cell view:
A -> [C1: $add] -> [C2: $mux] -> B
```

Internal networks can branch and reconverge; the braces represent a graph, not
necessarily a single serial chain. Other inputs, constants, carry signals and
control pins remain visible as context where needed.

## 2. Current schematic implementation

The current application is a terminal navigator with path text or graph JSON.
It provides structured schematic connectivity; it does not currently provide
an integrated interactive graphical canvas with cell expansion.

| Area | Current implementation and evidence |
| --- | --- |
| Netlist generation | `generate_netlist.py`, `NetlistGenerator.write_script()`: `read_slang`, hierarchy selection, `proc -noopt`, `memory_collect`, `opt_clean`, statistics, JSON export. The normal flow does not run the demo's gate synthesis. |
| Loading | `rtl_netlist/loading/ijson_loader.py` streams modules into a disk cache with a bounded module LRU. `loading/hierarchy_index.py` resolves module instances and signals. |
| Selection | `rtl_netlist/models.py`, `TraceSelection`: whole signal or explicit RTL bit indices. These modes control tracing granularity. |
| Traversal | `rtl_netlist/tracing/trace_engine.py`, `TraceEngine.trace()`: paths to next visible endpoints; hidden signals are followed automatically. Each result is `(edge_path, endpoint_selection)`. |
| Path coverage | Hidden traversal retains one shortest prefix per exact selection. Alternative hidden routes can remain in accumulated topology without every route appearing as a displayed path. |
| Cell ownership | `NetlistModel.cells` stores cells lazily. `Cell` contains instance identity, type, hierarchy, pins and sequential/submodule flags. It does not currently store raw parameters or attributes. |
| Connections | `GraphEdge.through_cell` associates a signal connection with a cell. `BitConnection` adds selected bit pairs. Edges do not retain the exact entry/exit pin occurrence used by a crossing. |
| Bit behavior | `tracing/connectivity.py`, `bit_dependencies()`: lane mappings for supported cells; conservative dependencies for other operators and controls. Structural dependencies are not simulated values. |
| Display | `rtl_netlist/cli/navigator.py`: `print_paths()` includes cell IDs between signals; test-only `capture_trace()` in `testing_env/schematic/scripts/trace_snapshot.py` serializes current paths. |
| Navigation | Connection numbers, `bits`, `signal`, direction changes, back, root and quit. No selectable cell list or cell/gate switch. |
| Existing gate prototype | `Demo/gate_level_view.py` wraps one hardcoded module/cell, retains referenced definitions, runs `synth -top ... -flatten`, checks, and writes gate JSON/DOT/SVG. It loads the entire source JSON and uses hardcoded paths/tool settings. |
| Prototype output | `Demo/cell_gate_output/` contains generated artifacts; the inspected statistics show one `$_AND_`. This demonstrates an isolated cell output, not inline expansion or coverage of every cell type. |

Current graph nodes represent signals. Cells annotate edges rather than existing
as independently selectable schematic nodes. Signal and bit caches already
survive mode changes; the new presentation should preserve that behavior.

## 3. Behavior after implementation

| Action | Planned behavior |
| --- | --- |
| Trace A toward B | Preserve existing endpoint navigation and bit selection; select the displayed path ending at B. If B is beyond the next visible endpoint, continue navigation and retain the chosen segments in the active trace route. |
| Switch to cell view | List crossed cell occurrences in route order, with hierarchy, type, traced pins/bits and expansion availability. Alias-only links remain wires. |
| Select a listed cell | Highlight its occurrence in the route and show cell details without moving the signal endpoint. |
| Expand selected cell | Replace that occurrence with its gate graph and reconnect its original input/output boundary pins. |
| Switch route to gate view | Lazily expand supported cells in the active route; retain unsupported cells as clearly labeled blocks. |
| Select an internal gate | Show gate type, parent cell, pin connections and selected trace bits; allow following its connected gates within the expansion. |
| Return to cell view | Collapse expansions while preserving endpoints, selected bits, direction and trace history. Retain reusable gate artifacts. |
| Change bits/direction | Recompute the active boundary/cone highlighting and cell list from the new trace. Reuse synthesized artifacts when their source cell has not changed. |

Keep three independent settings:

- **Trace granularity:** existing `signal` / `bit` selection.
- **Abstraction:** new `cell` / `gate` presentation.
- **Output format:** existing `paths` / `graph`.

Do not add `cell` and `gate` as values of `TraceSelection.mode`. A user must be
able to trace B in either abstraction. Gate view refers initially to generic
Yosys gates; mapping to a physical standard-cell library is a separate extension.

## 4. Proposed architecture and data contracts

### 4.1 Preserve the structural graph; add a presentation projection

Keep `BFSGraph`, existing cell identities, topology and bit caches authoritative.
Build a separate presentation graph from the active trace route. In that graph,
promote each crossed cell occurrence to a selectable block. Expansion replaces
the presentation block, leaving the original trace topology available for
collapse, history and comparison.

Use current route edges, rather than accumulated graph edges, to build
the cell list. The accumulated graph contains previous selections and directions.
Offer broader discovered-topology inspection separately if needed; do not claim
that a displayed path enumerates all possible A-to-B routes.

### 4.2 Add explicit route and pin provenance

Proposed records in `rtl_netlist/models.py`:

| Record | Required information |
| --- | --- |
| `TraceRoute` | Stable ID, root/current selections, direction, ordered chosen path segments and endpoint. Stores navigation choices needed to display the complete chosen A-to-B route. |
| `CellCrossing` | Route/segment/edge reference, cell ID, entry/exit pin names and positions, original signal RTL indices, traversal direction. Multiple valid pin crossings remain distinguishable. |
| `CellDetails` | Existing cell data plus parameters, attributes/source location when present, raw connection positions and display signal aliases. Missing source metadata is reported as unavailable. |
| `GateExpansion` | Artifact ID, original cell ID, gate graph, boundary mapping, synthesis metadata and state: unloaded/loading/ready/unsupported/error. |
| `SchematicViewState` | Active abstraction, selected route/crossing/gate and expanded crossing IDs. Signal navigation state remains separately owned. |

Record pin provenance while discovering/refining connections in `Connectivity`
and `TraceEngine`. Avoid reconstructing the crossing solely from an edge's
signal names: aliases, shared wires and repeated pin connections are ambiguous.
Keep a side table or explicit crossing collection so existing edge deduplication
does not discard distinct pin occurrences.

Boundary correspondence must be explicit:

```text
original instance + cell + pin + pin position
  <-> wrapper port + position
  <-> synthesized port net/constant
  <-> gate pin occurrences

original signal RTL index <-> original net/pin position
```

Map by port position, then restore RTL labels using `offset`/`upto` metadata.
Never join original and synthesized graphs using raw Yosys wire IDs or names:
the two netlists have independent namespaces. Namespace presentation gate IDs
under the original cell instance/crossing so repeated instances cannot collide.

### 4.3 Extract and synthesize the selected cell on demand

Create `rtl_netlist/gates/` with an extractor, synthesis service, boundary mapper
and artifact cache. Refactor the useful wrapper logic from the demo into this
service; the demo can become a caller after integration.

1. Resolve the original cell through the hierarchy/module store.
2. Read its full raw cell record, including width/sign parameters and attributes.
3. Create an isolated wrapper with complete pin widths and explicit boundary
   records. Preserve tied pins and constants without converting them into free
   inputs; handle aliases/shared nets explicitly.
4. Include only transitively referenced module definitions for submodule cells,
   preserving elaborated parameter specializations. Do not reload the whole
   design with `json.loads()`.
5. Generate a per-job Yosys script using the demo's generic synthesis flow as
   the starting point: read wrapper JSON, synthesize/flatten wrapper, check,
   export JSON and statistics. DOT/SVG export is optional presentation output.
6. Use configured `tools.yosys` and `tool_environment()`. Retain script/logs,
   enforce a timeout, and publish only complete validated artifacts.
7. Load output through a gate adapter, build pin-level connectivity, and verify
   that every boundary position resolves to a net, constant, or an explicit
   unused/disconnected state.
8. Reconnect the expansion at its recorded boundary. Retain the cell block on
   failure and show the reason with a retry option.

Start with generic combinational operators and test registers/submodules before
declaring support. Black boxes, unresolved modules, unsupported memories or
inout behavior need an explicit unsupported result if they cannot be expanded
correctly. Never fabricate internal gates.

Synthesis may remove gates, merge wires, produce constants or leave a direct
connection. Render those results faithfully. Do not require a one-to-one mapping
between original cells/nets and internal optimized gate names.

### 4.4 Preserve B and expose the relevant gate cone

Synthesize the complete selected cell once, then filter/highlight the gate graph
for the active crossing's boundary positions. For A-to-B, intersect forward
reachability from the selected ingress with backward reachability from the
selected egress. Show required off-route inputs as context, with their pins and
constants, rather than implying that A is the gate's only input.

Use explicit primitive pin dependency rules, including control and sequential
pins. Gate-level lane connectivity can improve an earlier conservative RTL
dependency; label a refined-away branch without silently changing the original
structural trace. Sequential edges need storage/clock/reset annotations, and
cycle-safe traversal. This view does not prove value-dependent influence or
timing through a register.

Recognize generic sequential gate families in the gate adapter; the existing
`SEQUENTIAL_CELL_TYPES` contains RTL cell types and is insufficient by itself
for arbitrary synthesized gate variants.

### 4.5 Cache without changing trace semantics

Key gate artifacts by source content/dependency digest, cell parameters and
connections, synthesis recipe/version, Yosys version and mapping options. Keep
instance-specific boundary bindings outside shared templates. Bit selection,
direction and presentation changes should not rerun synthesis of the same cell.
Invalidate on design/tool/recipe changes; use isolated temporary directories and
atomic publication. Bound loaded gate graphs and avoid eager synthesis of all
cells in large designs. Retain synthesis logs so expansion failures can be
diagnosed.

## 5. Interaction and output proposal

Implement CLI/API behavior first, using the existing output formats. Proposed
commands below are additions, not currently available commands:

| Command | Action |
| --- | --- |
| `cells` | Activate cell abstraction and list cells crossed by the active route. |
| `path N` | Choose the displayed path for inspection without advancing to its endpoint. |
| `cell N` | Select a cell occurrence and show its details. |
| `gates` | Expand the selected cell in place. |
| `gates all` | Expand supported cells on the active route, lazily with progress. |
| `gate N` | Inspect an internal gate and its connections. |
| `collapse N` | Collapse one selected route cell occurrence. |

Existing numeric connection selection continues to advance the signal trace;
cell/gate selection uses explicit commands. `b`/`r` preserve their existing signal
history meaning. Define route truncation on back and route clearing on root;
abstraction toggles do not insert signal history entries. A direction change
starts a route from the current selection while retaining reusable graph caches.

Add optional `schematic.abstraction` / `--abstraction cell|gate`, defaulting to
cell, in configuration and CLI startup. Keep the CLI path display unchanged; graph capture belongs to the schematic tests.
Extend graph output with versioned/additive `active_route`, `cell_crossings`,
`cell_details`, `expansions` and `presentation` fields. Preserve existing snapshot
fields and distinguish active presentation nodes from accumulated signal nodes.

In text output, show inline boundary/gate connectivity and a numbered gate
adjacency list for branching networks. For a graphical consumer of the snapshot,
use expandable cell groups, pin anchors, selection highlighting and a details
panel. DOT/SVG exports can provide a static expanded schematic; an exported SVG
alone does not implement interactive switching. No web framework is assumed by
this plan.

## 6. Implementation sequence

| Phase | Files/components | Completion evidence |
| --- | --- | --- |
| 1. Trace provenance | `models.py`, `tracing/connectivity.py`, `tracing/trace_engine.py`, `tracing/bfs_graph.py` | Ordered route/crossing records with stable pin positions for forward/backward and bit traces; existing trace results preserved. |
| 2. Cell inspection | New projection/cell-details module; `cli/navigator.py` | `cells`, `path N`, `cell N` show only active-route cells and correct metadata without changing the signal selection. |
| 3. Gate service | New `rtl_netlist/gates/`; reuse `tool_environment.py`; refactor demo | Selected parameterized operator/submodule produces validated gates and complete boundary correspondence using configured tools. |
| 4. Inline expansion | Projection, gate adapter and navigator | Selected block replaced in A-to-B context; partial/all expansion, internal inspection and collapse work with branches/constants/storage. |
| 5. Configuration/export | `configuration.py`, `main.py`, test-only `capture_trace()`, documentation | Independent abstraction setting, stable structured output and static expanded schematic export. |
| 6. Regression and scale | `testing_env/schematic/` cases/scripts; benchmark extensions | Acceptance cases below pass, old approved workflows remain valid, and repeated switches reuse artifacts without eager full-design synthesis. |

## 7. Verification and acceptance criteria

Use small deterministic fixtures with independently reviewed connectivity.
Compare boundary behavior/connectivity rather than unstable synthesized names.
Use the current graph harness for continuous CLI sessions and add targeted API
checks for boundary records and synthesis results.

1. **Multiple crossed cells:** A-to-B across hidden nets lists every cell on
   the chosen route in traversal order. Previous unrelated graph branches do not
   leak into that list. Multi-step navigation retains the chosen A-to-B route.
2. **Selection/details:** selecting each cell reports the correct instance,
   type, parameters, pins and bit positions, and keeps the signal selection.
3. **Inline replacement:** expanding a middle cell keeps its predecessor and
   successor connections, shows actual internal gate connectivity, and supports
   selecting internal gates. Expanding all supported cells shows the full route.
4. **Round trip:** cell -> gate -> cell preserves A, B, direction and selected
   route. Repeating the operation performs no new synthesis for unchanged cells.
5. **Bit correctness:** exercise nonzero offsets, ascending ranges, aliases,
   carry-dependent outputs, mux controls, constants, signed/unequal-width
   operators and tied pins. Assert boundary positions and expected dependency
   cones, including conservative RTL routes removed by gate refinement.
6. **Hierarchy:** repeated instances and parameter specializations retain distinct
   IDs and correct bindings. Submodule expansion includes its dependencies.
7. **Topology:** parallel connections, reconvergence, repeated cell occurrences,
   cycles, direct wires and optimized-away logic remain representable. No claim
   of exhaustive paths is made from the shortest-prefix trace list.
8. **Sequential/unsupported cases:** check D/Q, clock, reset and enable annotation;
   unsupported black boxes/memories/inout stay labeled blocks with a reason.
9. **Failure recovery:** missing tools, timeout, bad synthesis and missing boundary
   mappings leave the cell view usable; partial artifacts are never cached as ready.
10. **Regression/performance:** run the existing schematic suite with
    `python testing_env/schematic/scripts/run_graph_tests.py --all`; review any
    baseline changes. Measure cold expansion, cached expansion, new bit selection
    and memory on a larger design. Verify cache invalidation after source/tool
    changes and that unrelated cells are not synthesized.
11. **Behavioral validation:** for supported combinational fixtures, compare the
    wrapper's original and synthesized boundary functions with exhaustive small
    truth tables or an equivalence check. Validate supported sequential fixtures
    with an appropriate sequential equivalence check, not graph shape alone.

The feature is complete when a user can trace A to B, inspect the crossed
cells, select and expand a cell in that same route, inspect its gates, and switch
back while preserving trace context. The existing standalone demo is a useful
starting point; integration and boundary validation are the main remaining work.
