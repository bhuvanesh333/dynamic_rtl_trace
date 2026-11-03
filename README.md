# Dynamic RTL trace

Two independent backends serve different views of a design:

| Backend | Entry point | Purpose |
| --- | --- | --- |
| [Slang RTL source](rtl_source_trace/README.md) | `python -m rtl_source_trace` | Select a signal or RTL location; navigate drivers/loads in the terminal |
| [Yosys netlist](rtl_netlist/README.md) | `python main.py` | Explore synthesized structural signal/cell connectivity with optional bit refinement |

The Slang backend uses the [standalone AST exporter](pyslang/README.md).
It does not invoke Yosys. Both workflows should use matching source files,
includes, defines, top module, and parameter settings when comparing results.
There is no verified source-to-Yosys mapping between these backends yet.

## Try RTL source tracing in the CLI

```powershell
.\venv\Scripts\python.exe pyslang/dump_ast.py --sources tests/rtl_trace/sources.f --top trace_top --output logs/example_ast.json
.\venv\Scripts\python.exe -m rtl_source_trace --ast logs/example_ast.json --instance trace_top --signal-name q
```

Use connection numbers, `forward`, `backward`, `source N`, `b`, `r`, and `q`.
With only `--ast`, choose the instance and signal interactively. `--view graph`
prints schematic JSON in the terminal. No HTML or browser is required.
The source backend currently reports conservative whole-symbol dependencies;
see its README for supported constructs and limitations.

Run regression checks with:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests need the standalone SystemVerilog Slang compiler and verify terminal
navigation through a scripted CLI session. The [graph test harness](testing_env/README.md)
remains available for the existing Yosys CLI workflows.


## Complete command references

- [RTL tracing: every startup option, interactive command and example](rtl_source_trace/README.md#complete-cli-command-reference)
- [AST generation: every exporter option and example](pyslang/README.md#complete-exporter-options)
- [Existing Yosys netlist tracing and navigation](rtl_netlist/README.md)
- [Sequential graph test harness and report commands](testing_env/README.md)

### DFF commands

```powershell
cd C:\Bhuvanesh\formal_tool\dynamic_rtl_trace

# 1. Generate source-aware AST
.\venv\Scripts\python.exe pyslang/dump_ast.py --sources Design/test_designs/sequential/DFF/yosys_file/sources.f --top dff_example

# 2. Start interactive CLI tracing
.\venv\Scripts\python.exe -m rtl_source_trace --ast Design/test_designs/sequential/DFF/yosys_file/ast_source.json --instance dff_example --signal-name q --direction forward
```

At the navigation prompt:

```text
1
forward
backward
source
source 1
signal
occurrence
depth 2
events on
events off
control on
control off
graph
paths
issues
b
r
q
```

Connection numbers select the latest displayed endpoints. `source N` displays
that connection's RTL assignment. `b` goes back; `r` restores the root. Mode and
filter commands update the current traversal. Exact bit tracing is unsupported
in the source backend. See the command references above for selection by source
location, instance prompts, graph JSON output, scripted sessions and defaults.
