# RTL source lookup and dependency indexing

`rtl_trace` uses an elaborated Slang AST to locate RTL signals and report their
declarations, direct dependencies, and assignment source locations. It operates
independently of the Yosys netlist/schematic backend.

The application can bridge the two backends with top-level config
`rtl_to_schematic: true` (CLI `--rtl-to-schematic`). It uses the original
`source_matches()` result as the schematic root instead of printing an RTL
dependency report. The default false preserves the independent workflows.
See [source-to-schematic configuration](../data/README.md).

On Windows, Slang generation gets its tool environment from the suite's
`environment.bat` through the shared `tool_environment.py` helper. The captured
environment is cached per suite installation per Python process and reused by
Yosys generation too. No manual DLL-path setup is required for OSS CAD Suite;
the parent Python environment stays unchanged. Standalone installations without
the batch file and non-Windows tools inherit the calling environment. Activation
failure stops generation; reusing an existing AST does not activate the suite.

The current command produces a one-hop report. Interactive multistep RTL
navigation and exact bit-level dependency analysis are not implemented.

## Start here: follow one signal through the code

Read these methods in order. You do not need to understand SQL before reading
hierarchy or dependency analysis.

| Question | File and method |
| --- | --- |
| What runs first? | `loading/ast_index.py`: `from_file()`, then `build_semantic_index()` |
| What are the analysis stages? | `indexing/semantic_index.py`: `build()` |
| Where does each instance/signal belong? | `indexing/hierarchy_index.py`: `build()`, `enter_instance()` |
| How do ports and declarations become one signal? | `indexing/signal_index.py`: `add_signal()`, `resolve_ports()` |
| What does an assignment read/write? | `indexing/dependency_index.py`: `walk()`, `collect_assignment()`, `assignment_reads()` |
| How are parent and child ports connected? | `indexing/dependency_index.py`: `connect_input_port()`, `connect_output_port()` |
| Where is SQL executed? | `storage/repository.py`: `RtlRepository` |
| What are the table columns? | `storage/schema.py`: `TABLE_SCHEMAS` |
| How is raw JSON stored? | `loading/ast_store.py`: `import_json()` |
| How is a selected source location reported? | `cli/query.py`: `source_matches()`, `print_report()` |

### The build sequence

```text
AstIndex.from_file(path)
    -> AstStore: stream JSON into raw nodes; expose lazy object/array views

ast.build_semantic_index()
    -> SemanticIndex.build()
        -> create_tables(): reset semantic records if a rebuild is needed
        -> HierarchyIndexer.build(): register instances, signals, ports, blocks
        -> SignalIndexer.resolve_ports(): link port and declaration addresses
        -> DependencyIndexer.build()
            -> collect_block_assignments(): analyze RTL statements
            -> port_connections(): connect parent and child signals
        -> mark the build complete and commit
```

A matching completed cache skips rebuilding. A failure rolls the semantic build
back. Semantic version 9 classifies element/range indices on either side of an
assignment as `selection` dependencies. Older caches rebuild their semantic
records automatically from the existing raw AST, without a new Slang export.
Semantic schema version 8 removed three unused columns:
`rtl_instances.body`, `rtl_instances.scope`, and `rtl_blocks.scope`. Opening a
version 7 cache automatically rebuilds semantic tables from the existing raw
`nodes` table; it does not require re-exporting or re-importing the AST.

All eleven semantic tables have active uses. In particular, `rtl_bodies` resolves
shared body references and `rtl_blocks` passes a disk-backed work list from
hierarchy indexing to dependency extraction. Signal scope remains in
`rtl_signals.scope`, where scoped signal lookup and reports use it.

### DFF walkthrough: from JSON to a dependency

The portable regression fixture is `tests/fixtures/rtl_trace/dff_ast.json`. It
contains `top_module_dff.u_dff`, an instance of module `dff_example`, with:

```systemverilog
always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)
        q <= 4'b0000;
    else if (en)
        q <= a;
end
```

1. `HierarchyIndexer.enter_instance()` combines the parent scope
   `top_module_dff` and child name `u_dff` into `top_module_dff.u_dff`.
2. The hierarchy walker sees `Variable q`. `SignalIndexer.add_signal()` saves
   its declaration in `rtl_signals` and its address in `rtl_aliases`.
3. `resolve_ports()` follows `Port q.internalSymbol` to that variable. The port
   address becomes another alias for the same signal, and its direction becomes
   `output`. It does not create a second semantic signal for the port.
4. The hierarchy walker also records the `ProceduralBlock` in `rtl_blocks`.
5. `DependencyIndexer.walk()` enters the `Timed` node and remembers its timing
   expression as an `event` guard. Entering each `Conditional` adds a `control`
   guard. These guards belong only to that subtree.
6. At `q <= a`, `collect_assignment()` finds write `q`; `assignment_reads()` finds
   data `a`, controls `rst_n` and `en`, and events `clk` and `rst_n`.
7. `add_assignment()` saves accesses, then the repository creates an edge from
   each read to each write. Backward lookup of `q` can now use those edges.

```text
a      --data----> q
rst_n  --control-> q
en     --control-> q
clk    --event---> q
rst_n  --event---> q
```

The reset assignment is separate. Its constant RHS has no signal data read, but
its write, control, and event accesses are still recorded. Port connections add
parent-to-child input edges and the child `q` to parent `out` edge.

For this fixture the completed index has 2 instances, 10 signals, 10 ports,
7 assignments, 13 edges, and 0 issues. Four input and one output connection
account for five of those assignment records.

### What a traversal frame means

`ScopeFrame` replaces a positional tuple with named fields:

```python
ScopeFrame(
    remaining_nodes=iter(top_instances.values()),
    instance_path=None,
    scope_path="",
)
```

It means: visit the remaining top-level nodes; no owning instance has been
entered yet; the starting scope is empty. Entering an instance pushes another
frame for its body. Finishing that body pops the frame and resumes its parent.
An explicit stack avoids Python's recursion limit and keeps lazy AST subtrees
on disk.

`JsonContainerFrame` similarly names the raw JSON parser's open container,
pending property name, and next array index. `StatementFrame` carries surrounding
conditions/events. `ReferenceFrame` carries a reference role. `GuardExpression`
names each remembered condition or timing expression. None of these frames
copies a complete AST body.

### Run the regression checks

From the repository root, using a Python environment with `requirements.txt`:

```sh
python -m unittest discover -s tests -v
```

The tests use the checked-in DFF export and small Slang-shaped AST builders;
they do not need Slang or Yosys installed. They cover ownership, shared bodies,
generated paths, instance arrays, dependency roles, source spans, reports,
unsupported constructs, cache reuse, and failed-build rollback.

## Quick start

Run these commands from the repository root, with the Python environment active:

```powershell
cd C:\Bhuvanesh\formal_tool\dynamic_rtl_trace
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Generate an AST and query a signal:

```powershell
python main.py --config data/input.json --ast --rerun-ast --no-schematic --source-file Design/test_designs/sequential/DFF/rtl/dff.sv --source-line 14 --source-column 13 --module dff_example --direction backward
```

Reuse the previous AST and its SQLite indexes:

```powershell
python main.py --config data/input.json --ast --no-rerun-ast --no-schematic --source-file Design/test_designs/sequential/DFF/rtl/dff.sv --source-line 14 --source-column 13 --module dff_example --direction backward
```

Use an exact instance path instead of a module name:

```powershell
python main.py --config data/input.json --ast --no-rerun-ast --no-schematic --source-file Design/test_designs/sequential/DFF/rtl/dff.sv --source-line 14 --source-column 13 --module dff_example --direction backward
```

Load an AST exported elsewhere, without running Slang:

```powershell
python main.py --ast --ast-file "C:/exports/ast_source.json" --no-schematic --source-file Design/test_designs/sequential/DFF/rtl/dff.sv --source-line 14 --source-column 13 --module dff_example --direction backward
```

Relative source locations in the AST resolve from the AST JSON directory.
Keep that directory layout when reusing or moving an export. Foreign-platform absolute paths
are displayed as exported; the command does not map Linux paths to Windows paths.

## Technique: static analysis of an elaborated AST

The backend analyzes source structure after Slang has resolved names and
elaborated the configured top or automatically discovered root modules. It does not simulate signal values or execute RTL.

```text
Workspace RTL files + includes + defines
                 |
        standalone Slang compiler
                 |
          ast_source.json
                 |
       ijson streaming event parser
                 |
      SQLite raw AST store + lazy views
                 |
      hierarchy and declaration indexes
                 |
     assignment reads/writes and dependencies
                 |
       module/instance + signal query
                 |
   source file, line/column, IDs and direct paths
```

### 1. Source preparation and export

`RtlSources`, defined outside this package in `rtl_sources.py`, discovers `.sv`
files, excludes files directly included by another discovered source, and writes
include directories plus `SYNTHESIS=1` to `sources.f`.

`RtlTraceAst.generate()` runs standalone SystemVerilog Slang with:

```text
slang --single-unit -f sources.f --ast-json <temporary.json> --ast-json-source-info
```

Optional `design.top` / `--top` selects a top; otherwise roots are discovered
automatically. Compiler diagnostics go to
`ast_source.log`. Export validation streams the temporary JSON; only a successful,
valid export replaces `ast_source.json`. A failed export preserves the old JSON
and stops the run.

### 2. Streaming storage instead of loading the whole document

`AstStore` uses `ijson.basic_parse()` to process JSON events. It inserts records
in batches into SQLite's `nodes` table:

```text
node ID | parent ID | property name/array index | kind | scalar value
```

`AstObject` and `AstArray` are lazy views. Looking up an instance does not load its
whole body into a Python dictionary. Children are fetched through SQLite queries
when accessed. Iterator frames allow traversal without a worklist containing
every descendant.

This matters because a top-level OpenTitan instance can contain most of a large
AST. Parsing one complete top instance at a time would still consume substantial
RAM. The store instead handles individual events and nested containers.

Import memory depends on parser buffers, nesting depth, individual scalar sizes,
and database buffers. SQLite's page cache is configured to approximately 8 MiB;
this is not a limit on the entire Python process. First imports consume time and
additional disk space. Slang's own compilation/export memory is unaffected.

### 3. Hierarchy indexing

`HierarchyIndexer` records instances and their parent paths. Generate scopes and
fixed instance arrays retain their indices:

```text
top
top.u1
top.u2
top.g[1].u
top.arr[3]
```

Slang can serialize a repeated instance body as an address reference. The backend
resolves that reference to the shared AST body while retaining separate semantic
signal identities for each instance.

### 4. Declaration and port resolution

`SignalIndexer` records nets and variables with their instance, scope, type,
source location and declaration address. A port and its internal declaration
are linked through Slang's `internalSymbol` reference:

```text
Port q: direction = Out
  internalSymbol -> Variable q
```

The port provides direction metadata; assignments normally reference the internal
declaration. Both addresses resolve to the same semantic signal in that instance.
Signals are not merged merely because they have the same name.

### 5. Assignment and dependency extraction

`DependencyIndexer` identifies assignment targets, reads, surrounding conditions,
and timing-event references. It stores reads/writes separately and derives edges
from each read to each write belonging to that assignment.

| Role | Meaning |
| --- | --- |
| `data` | Signal used by the assigned expression |
| `control` | Condition controlling a branch or ternary selection |
| `event` | Timing dependency, such as a clock or asynchronous reset |
| `selection` | Index or range bound selecting a read or written element/range |

Input and output port connections create structural edges between parent and
child instance signals. Timing events remain `event` dependencies: the backend
does not assume that every edge-sensitive signal is a clock.

For `assign selected_bit = bus[bit_index];`, `bus` supplies a `data` dependency
and `bit_index` supplies a `selection` dependency. Forward data tracing from the
actual index use stops with no next data source; backward from the assignment
target reports both roles. If a signal is used as data and as an index in the
same assignment, forward tracing continues only from its data occurrence.

### 6. Query through indexes

`RtlSignalQuery` resolves the module/instance and selected signal, then prints its
declaration and direct dependency records. Backward queries look up edges by
target; forward queries look them up by source. This avoids rescanning the AST
for each query.

## Example: combinational assignment

```systemverilog
module comb(input logic a, b, output logic y);
    assign y = a & b;
endmodule
```

The AST contains an assignment with a reference to `y` on the left and an AND
expression containing references to `a` and `b` on the right. Derived records are:

```text
Assignment A1
  writes: y
  data reads: a, b
  source: assignment file and line/column

Dependencies:
  a --data, A1--> y
  b --data, A1--> y
```

Backward from `y` returns `a` and `b`. Forward from `a` returns `y`. The assignment
ID in this example is illustrative; actual IDs come from the current cache.

## Example: register with enable

```systemverilog
always_ff @(posedge clk)
    if (enable)
        q <= a + b;
```

Derived dependencies into `q` are:

```text
a      --data----> q
b      --data----> q
enable --control-> q
clk    --event---> q
```

The assignment record also preserves `nonblocking=True` and its source location.
These edges describe structural dependencies, not cycle-by-cycle values or
implicit state retention when enable is false.

## Example: declaration lookup output

The repository's current example contains `top_module_dff.u_dff`, whose module
definition is `dff_example`. Querying `q` prints fields similar to:

```text
RTL signal lookup
Module: dff_example
Instance: top_module_dff.u_dff
Scope: top_module_dff.u_dff
Signal: q
Type: logic[3:0]
Direction: output
Declaration: C:/.../rtl/dff.sv:7:24
Exported source file: ../rtl/dff.sv
Source line: 7; column: 24
Declaration ID: <Slang declaration address>
AST node ID: <raw SQLite node ID>; signal index ID: <semantic ID>
```

The declaration identifies where the signal was declared. Dependency entries and
write-assignment entries identify where values are assigned. These locations can
be different. Paths, line numbers and IDs depend on the actual export.

Each returned dependency or use also prints the next selector explicitly. For
a data query on `bus` at `8:27`:

```text
1. bus_operations_example.selected_bit (data, source index 4)
   Next source index: 4
   Next source: Design/test_designs/bus_operations/bus_operations_example/rtl/bus_operations_example.sv:8:12
   Next module: bus_operations_example
```

For the next query, use that file with `--source-file`, its line and column with
`--source-line` and `--source-column`, and `Next module` with `--module`. The
numeric `Next source index` identifies the signal in the current cache; it is not
a CLI selector. The next location is a verified endpoint token in the linking
statement when available, or the endpoint's declaration for a hierarchy boundary.
Declaration-use reports point directly to the reported use. Missing export
coordinates are shown as unavailable rather than guessed.

## Mandatory source-location input

Enabled RTL tracing requires file, line and column in `rtl_trace.select`:

```json
{
    "file": "Design/test_designs/sequential/DFF/rtl/dff.sv",
    "line": 14,
    "column": 13,
    "module": "dff_example"
}
```

All three location fields are compulsory, whether generating or reusing an AST.
Line and column are positive one-based integers. Module filtering is optional; instance/scope are detected automatically. Missing fields produce a config
validation error before compilation or loading. An enabled empty selector is not
accepted. Disabling RTL tracing removes this requirement.

```powershell
python main.py --config data/input.json --ast --no-schematic --source-file Design/test_designs/sequential/DFF/rtl/dff.sv --source-line 14 --source-column 13 --module dff_example --direction backward
```

Forward and backward queries both start from the signal resolved at that location.
Declaration locations and indexed expression reference spans are supported.
Expression end columns are exclusive. Module plus location is sufficient. When
that location appears in repeated instances or generated scopes, each matching
signal is reported separately with its instance and scope. Instance/scope names are output metadata, not accepted input selectors. The AST must match the source revision.
File arguments resolve from the shell working directory. Exported relative paths
resolve from the AST JSON directory.

`--source-index` and name-only RTL CLI selection have been removed. Index IDs in
reports remain metadata valid only for the same AST/cache. Programmatic semantic
APIs can still find signals by name or ID. `--signal-name` now belongs only to the
schematic workflow.

| Option | Purpose |
| --- | --- |
| `--ast` / `--no-ast` | Enable/skip RTL AST processing |
| `--rerun-ast` / `--no-rerun-ast` | Generate AST/reuse JSON |
| `--ast-file PATH` | Load an existing AST; incompatible with regeneration |
| `--no-schematic` | Skip the schematic workflow |
| `--source-file PATH` | RTL source file; mandatory via config or CLI |
| `--source-line N` | One-based line; mandatory via config or CLI |
| `--source-column N` | One-based column; mandatory via config or CLI |
| `--module NAME` | Filter RTL source matches by module |
| `--direction forward` / `backward` | Dependency direction |
| `--slang-executable PATH` | Standalone Slang override |
| `--top MODULE` | Override the elaboration top for regenerated JSON |

CLI flags override matching config fields. Shared settings are `design.workspace`
and `design.output_dir`; workflow controls are `rtl_trace.enabled` and `rtl_trace.rerun`.

## Python API

```python
from rtl_trace import AstIndex

path = "Design/test_designs/sequential/DFF/yosys_file/ast_source.json"
with AstIndex.from_file(path) as ast:
    rtl = ast.build_semantic_index()
    print(rtl.summary())
    for instance in rtl.instances():
        print(instance.path, instance.module_name)

    signal = rtl.find_signal("top_module_dff.u_dff", "q")
    print(signal.type, signal.direction, signal.source)

    for edge in rtl.dependencies(signal.id, direction="backward"):
        source = rtl.signal(edge.source_id)
        assignment = rtl.assignment(edge.assignment_id)
        print(source.instance_path, source.name, edge.role, assignment["source"])

    # Constant assignments can have writes without an incoming signal edge.
    for assignment in rtl.assignments_for(signal.id):
        print(assignment, rtl.accesses(assignment["id"]))

    for issue in rtl.issues():
        print(issue)
```

Keep the index open while using lazy views and semantic queries. Closing it
releases SQLite resources while retaining the persistent cache.

## Folder structure

```text
rtl_trace/
    __init__.py                 # Public imports
    models.py                   # Shared records
    generation/
        rtl_trace_ast.py        # Standalone Slang export
    loading/
        ast_store.py            # Streaming SQLite storage and lazy views
        ast_index.py            # Root validation and store lifecycle
    indexing/
        semantic_index.py       # Build coordination and public query API
        hierarchy_index.py      # Elaborated hierarchy and generated scopes
        signal_index.py         # Declarations, ports and symbol resolution
        dependency_index.py     # Assignment reads/writes and dependencies
        helpers.py              # Shared traversal and path helpers
    storage/
        schema.py              # Semantic table definitions and indexes
        repository.py          # Named SQL operations and query decoding
    cli/
        query.py                # Source selection and reporting
```

Public imports are `from rtl_trace import AstIndex, RtlTraceAst, RtlSignalQuery`.
Internal modules use the categorized paths above. CLI commands are unchanged.
Old flat internal import paths have been removed rather than kept as wrappers.

## Files and classes

| File | Classes and responsibilities |
| --- | --- |
| `generation/rtl_trace_ast.py` | `RtlTraceAst`: executable resolution and validated AST export |
| `loading/ast_store.py` | `AstStore`, `AstObject`, `AstArray`: streaming import and lazy reads |
| `loading/ast_index.py` | `AstIndex`: root validation, top-instance collection and store lifecycle |
| `indexing/semantic_index.py` | `SemanticIndex`: build coordination, cache reuse and public API |
| `storage/schema.py` | `TABLE_SCHEMAS`: semantic table definitions and indexes |
| `storage/repository.py` | `RtlRepository`: SQL writes, lookups and record decoding |
| `indexing/hierarchy_index.py` | `HierarchyIndexer`: instance/scope traversal and shared bodies |
| `indexing/signal_index.py` | `SignalIndexer`: declarations, ports and aliases |
| `indexing/dependency_index.py` | `DependencyIndexer`: assignments, reads/writes and dependencies |
| `cli/query.py` | `RtlSignalQuery`: CLI signal selection and source reports |
| `models.py` | Small instance, signal, source-location and dependency records |

## Cache and identity

Raw AST nodes and derived `rtl_*` tables live in
`.ijson_cache/<ast file name>.sqlite` beside the input JSON (for example
`ast_source.sqlite`). Semantic tables include
instances, signals, aliases, ports, assignments, accesses, edges and issues.

Without `--rerun-ast` the existing SQLite file is reused when it matches the JSON.
With `--rerun-ast` (or `AstIndex.from_file(..., rebuild=True)`) it is rebuilt and
overwritten, so there is one cache file per AST and no stale copies.

The file stores a signature of the resolved JSON path, size, timestamps and raw-store
format version; a mismatch also overwrites it. Semantic schema versions control rebuilding of derived tables. Completed
semantic builds are published transactionally; failed builds roll back. File
signatures are not content hashes, and reuse does not check RTL source freshness.

Slang declaration addresses, raw SQLite node IDs and semantic signal IDs have
different meanings. None should be treated as stable across new exports or cache
rebuilds. Each repeated instance has its own semantic identities, even when its
body is shared in the AST.

Old cache generations remain on disk. They can be removed when no process has
them open. Importing a large AST can require substantially more disk space than
the original JSON; a real 1.5 GB AST has not been benchmarked in this implementation.

## Supported analysis and limits

Current extraction covers continuous and basic procedural assignments,
conditional branches and ternary expressions, common assignment targets,
input/output connections, generated scopes, fixed instance arrays, and resolvable
hierarchical references.

The analysis is conservative at whole-signal level. Slices and concatenations can
produce whole-symbol relationships; they do not provide exact bit mappings.
Procedural statement ordering, value propagation, implicit register/latch hold
behavior, and function/task execution are not simulated.

Case/loop semantics, calls, declaration initializers, inout/ref ports, unsupported
scope members, and unresolved or ambiguous symbols produce issues where
encountered. Dependencies involving those constructs may be incomplete. An empty
dependency result is not proof that a signal has no drivers; check writes and
issues as well. Source locations may be absent on generated nodes.

Export problems and Python loading problems are separate: Slang can fail before
JSON is published, while AST loading/indexing can fail on malformed data, disk
errors, or unsupported shapes. See `ast_source.log` for compiler failures.

## Suggested reading order

1. `models.py`: understand the returned records.
2. `generation/rtl_trace_ast.py`: follow RTL-to-AST export.
3. `loading/ast_store.py`: follow event import and lazy child lookup.
4. `loading/ast_index.py`: follow root validation and top-level selection.
5. `indexing/semantic_index.py`: follow `build()`, then the separate hierarchy,
   signal and dependency index modules.
6. `storage/schema.py` and `storage/repository.py`: inspect SQL only when needed.
7. `cli/query.py`: follow module/signal selection and source reporting.
