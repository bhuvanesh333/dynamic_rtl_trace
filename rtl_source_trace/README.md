# RTL source tracing and linked schematic

This backend uses the standalone SystemVerilog Slang AST. It has no Yosys runtime dependency. The existing `main.py` and `rtl_netlist/` backend remain available for structural netlist tracing.

## End-to-end example

Run from the project root. Export an AST first:

```powershell
.\venv\Scripts\python.exe pyslang/dump_ast.py --sources Design/test_designs/sequential/DFF/yosys_file/sources.f --top dff_example
```

Start the interactive CLI navigator:

```powershell
.\venv\Scripts\python.exe -m rtl_source_trace --ast Design/test_designs/sequential/DFF/yosys_file/ast_source.json --instance dff_example --signal-name q --direction forward
```

With only `--ast`, the CLI prompts for an instance and signal. `--module` is an alias for `--instance`; supply an elaborated instance path. To start from an exact occurrence instead, use `--file`, `--line`, `--column`, and optionally `--instance`.

| Command | Action |
| --- | --- |
| Connection number | Navigate to that signal |
| `forward` / `backward` | Show loads / drivers of the current selection |
| `b` / `r` / `q` | Back / original root / quit |
| `source` | Display current occurrence or declaration with a caret |
| `source N` | Display the RTL operation behind connection N |
| `signal` / `occurrence` | Trace all variable relationships / selected occurrence operations |
| `depth N` | Set signal expansion depth |
| `events on` / `events off` | Include / exclude clock/event dependencies |
| `control on` / `control off` | Include / exclude controls and selectors |
| `paths` / `graph` | Numbered connections / schematic JSON in the terminal |
| `issues` | Show unsupported constructs and incomplete mappings |

Direction changes preserve the current signal and navigation history. Back/root preserve the active direction. Navigation endpoints use variable selections; the root retains its original source occurrence. Exact bit tracing is not supported by this backend. EOF and Ctrl+C exit cleanly. No browser or HTML is used.

For the DFF, `q` traces forward to `vc`; backward from `q` traces to `d`. Register update operations retain the assignment lines. Nonblocking assignments represent sequential dependencies, not same-cycle value propagation.

Use `--output` to export a selection and schematic JSON and exit without navigation:

```powershell
.\venv\Scripts\python.exe -m rtl_source_trace --ast Design/test_designs/sequential/DFF/yosys_file/ast_source.json --file Design/test_designs/sequential/DFF/rtl/dff.sv --line 10 --column 11 --instance dff_example --direction forward --depth 2 --output logs/dff_rtl_trace.json
```

`--file` is relative to the shell's working directory; line and column are 1-based, and range ends are exclusive. `--depth` counts signal-to-signal steps through operations. Default depth is one. `--data-only` excludes control/selector dependencies; `--include-events` includes clock/event dependencies.

By default, selecting an occurrence resolves its variable and follows all of that variable's relationships in the requested direction. `--occurrence-only` restricts the first step to operations associated with that occurrence. A read occurrence has loads through that operation; a write occurrence has drivers through that operation. The opposite direction can have no connections in occurrence-only mode. Declaration selections have no operation filter and trace the variable.

## Complete CLI command reference

All examples use PowerShell from the project root:

```powershell
cd C:\Bhuvanesh\formal_tool\dynamic_rtl_trace
$ast = 'Design/test_designs/sequential/DFF/yosys_file/ast_source.json'
$rtl = 'Design/test_designs/sequential/DFF/rtl/dff.sv'
```

These variables shorten the examples below. They last for the current PowerShell session.

### Help and start selection

```powershell
# Print all startup options
.\venv\Scripts\python.exe -m rtl_source_trace --help

# Choose both instance and signal interactively
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast

# Choose a signal interactively within an instance
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example

# Start at a named signal; forward is the default
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example --signal-name q

# Equivalent instance alias
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --module dff_example --signal-name q

# Start with drivers rather than loads
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example --signal-name q --direction backward

# Start at q on the RHS of vc <= q (the local DFF example)
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --file $rtl --line 10 --column 11 --instance dff_example

# Restrict the first traversal step to that exact occurrence's operations
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --file $rtl --line 10 --column 11 --instance dff_example --occurrence-only
```

At the instance prompt, enter a displayed number or full instance path. At the signal prompt, enter a displayed number, signal name, or full symbol ID. Enter `q` at either prompt to exit. Source selection requires file, line, and column together and cannot be combined with `--signal-name`. Shared module source requires `--instance` to resolve ambiguity. The DFF line numbers are specific to that RTL file; inspect your own source before selecting a location.

### Trace settings and terminal graph

```powershell
# Expand up to three signal-to-signal steps
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example --signal-name d --depth 3

# Exclude conditional and LHS selector dependencies
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example --signal-name q --data-only

# Include clock/event relationships
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example --signal-name clk --include-events

# Show source-linked graph JSON plus numbered connections in the terminal
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example --signal-name q --view graph

# Explicit default numbered path view
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example --signal-name q --view paths

# Export JSON and exit instead of starting navigation
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example --signal-name q --direction backward --output logs/dff_drivers.json

# Older AST without a context sidecar: provide its original compiler cwd
.\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --source-base Design/test_designs/sequential/DFF/yosys_file --instance dff_example --signal-name q
```

`--output` includes the selection, directional trace, endpoints, diagnostics, and source-linked schematic snapshot. Supply a complete selection for an unattended export; otherwise instance/signal prompts still appear. `--view graph` remains interactive and does not save a file.

### Every startup option

| Option | Meaning / default |
| --- | --- |
| `-h`, `--help` | Print help and exit |
| `--ast PATH` | Required source-aware Slang AST JSON |
| `--source-base PATH` | Original Slang compilation cwd; required for older ASTs without context metadata |
| `--instance PATH` | Elaborated instance path; otherwise prompted for named-signal selection |
| `--module PATH` | Alias of `--instance`; also expects an instance path |
| `--signal-name NAME` | Signal name or full symbol ID within the instance; otherwise prompted |
| `--file PATH` | RTL file for exact source selection; shell-relative or absolute |
| `--line N` | 1-based source line; requires file and column |
| `--column N` | 1-based source column; range end is exclusive |
| `--direction forward\|backward` | Loads / drivers; default `forward` |
| `--depth N` | Positive number of signal-to-signal expansion steps; default `1` |
| `--occurrence-only` | Restrict the first step to selected occurrence operations; default off |
| `--data-only` | Exclude control and selector edges; default includes them |
| `--include-events` | Include clock/event edges; default excludes them |
| `--view paths\|graph` | Numbered connections / terminal schematic JSON; default `paths` |
| `--output PATH` | Write JSON and exit; default starts interactive navigation |

### Every interactive command

Type these at the navigation prompt, not at PowerShell:

| Command | Effect |
| --- | --- |
| `1`, `2`, ... | Navigate to the corresponding currently displayed endpoint |
| `forward` | Trace loads of the current selection |
| `backward` | Trace drivers of the current selection |
| `source` | Print selected occurrence or current signal declaration with a caret |
| `source 1`, `source 2`, ... | Print the RTL operation associated with that numbered connection |
| `signal` | Trace all variable relationships at the current signal |
| `occurrence` | Restrict the first step to occurrence operations if the current selection has them |
| `depth 1`, `depth 2`, ... | Change expansion depth to a positive integer |
| `events on` | Include clocks and other event dependencies |
| `events off` | Exclude event dependencies |
| `control on` | Include condition/control and LHS selector dependencies |
| `control off` | Exclude condition/control and LHS selector dependencies |
| `paths` | Display numbered text connections |
| `graph` | Display schematic JSON followed by numbered connections |
| `issues` | Print model limitations / unsupported constructs |
| `b` | Restore the previous selection; keep active direction and settings |
| `r` | Restore the original selection and clear history; keep active direction and settings |
| `q` | Exit |
| Ctrl+C / EOF | Exit cleanly; on Windows EOF can be sent using Ctrl+Z then Enter |

Commands are case-insensitive. Connection numbers are local to the latest display and may change after a setting/direction change. `bits ...` is recognized only to report that exact bit tracing is unsupported; it does not change the selection. To select an entirely different source occurrence or instance, restart with new CLI arguments. There is no in-session `select` command.

Example session, starting at `q` in forward mode:

```text
source
source 1
1
b
backward
source 1
events on
graph
paths
r
q
```

### Repeatable fixture and checks

```powershell
# Repository fixture with multiple instances, expressions and hierarchy ports
.\venv\Scripts\python.exe pyslang/dump_ast.py --sources tests/rtl_trace/sources.f --top trace_top --output logs/example_ast.json
.\venv\Scripts\python.exe -m rtl_source_trace --ast logs/example_ast.json --instance trace_top --signal-name q --direction backward

# Script a short CLI conversation
@('source', '1', 'b', 'backward', 'source 1', 'q') | .\venv\Scripts\python.exe -m rtl_source_trace --ast $ast --instance dff_example --signal-name q

# Run the regression suite
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

After modifying RTL or compilation settings, regenerate the AST with `pyslang/dump_ast.py` before tracing. See the [complete AST exporter reference](../pyslang/README.md).

## Architecture

```mermaid
flowchart TD
    A[RTL + source list + includes + defines + top] --> B[Standalone Slang elaboration]
    B --> C[AST JSON + compilation context]
    C --> D[Instance-qualified source index]
    D --> E[Shared signal and operation graph]
    F[CLI selection: file, line, column, instance] --> D
    D --> G[Resolved variable and occurrence]
    G --> H[Directional dependency traversal]
    E --> H
    H --> I[Source-linked schematic and reached signals]
    I --> J[Choose connection or display its RTL source]
    J --> G
```

| File | Responsibility |
| --- | --- |
| `../pyslang/dump_ast.py` | Standalone AST export with source ranges and compilation context |
| `rtl_model.py` | Iterative JSON traversal and source-range helpers |
| `source_index.py` | Hierarchy expansion, symbol/occurrence indexing, operation/dependency construction |
| `trace_engine.py` | Directional, depth-bounded traversal with cycle detection |
| `schematic.py` | Source-linked schematic JSON snapshots |
| `navigator.py` | Interactive terminal navigation and RTL source display |
| `__main__.py` | CLI selection, navigation and JSON export |

Serialized AST addresses are used only to resolve references within one export. Public symbol IDs are instance-qualified; operations and occurrences receive generated IDs. Shared serialized module bodies are expanded separately for each instance. Generated IDs are not a persistent identity across design edits.

## Supported semantics and limits

Implemented: nets/variables/parameters, declaration and named-reference selection, blocking and nonblocking assignments, constant initializers, expression inputs, continuous assignments, if/case control dependencies, direct module input/output port relationships, sequential update operations, and separately selectable event dependencies. Slices, concatenations, arithmetic, selectors, and hierarchy expressions currently produce **conservative whole-symbol dependencies**; exact bit influence is not implemented.

This is a source dependency schematic, not a synthesized gate schematic or simulator. Assignments are represented as operation nodes with expression/operator metadata. It does not draw an individual node for every subexpression or merge a procedural block into a canonical mux/register circuit. Multiple assignments are possible source dependencies; procedural ordering, branch feasibility, latch inference, and active runtime branches are not resolved. Clock/reset events retain a generic `event` relationship; reset versus clock is not inferred from signal names.

Functions/tasks with hidden dependencies or side effects, loops, interfaces/modports, inout connections, scoped/generated instances, cross-scope hierarchical references, and other unhandled AST constructs are not fully supported. Limitations are returned in `diagnostics` and available through the `issues` command. Results in a model with limitations may be incomplete; an empty result is not proof of no driver/load. Only indexed occurrences can be selected. The export/index loads the AST into RAM and is not yet a streaming large-design implementation.

Exports now include `ast_source.context.json`: compilation cwd, source list, top, executable, source hashes, and AST hash. The index rejects changed recorded source files and mismatched AST/context pairs. Older exports require `--source-base` pointing to the original compilation cwd and cannot verify freshness. The exported source list supplies includes and macros; regenerate after changing any compilation settings or inputs. The context records source files reported in the AST and the main file list; it is not a complete dependency manifest for every preprocessor include.

The compiler path can be provided directly with `--slang-executable`; the Yosys executable setting is used only as a default hint for locating its sibling `slang.exe`.

## Verification

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests compile real fixtures with standalone Slang and verify drivers/loads, precise ranges, repeated instances with shared AST bodies, hierarchy input/output links, if/case controls, slice selectors, continuous assignments, initializers, events, occurrence filtering, source/schematic mapping, stale sources, failure preservation, and cycles. Compiler tests skip explicitly when standalone Slang is unavailable.
