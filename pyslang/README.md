# Standalone SystemVerilog Slang AST export

```powershell
.\venv\Scripts\python.exe pyslang/dump_ast.py --sources Design/test_designs/sequential/DFF/yosys_file/sources.f --top dff_example
```

The runner launches standalone **SystemVerilog** Slang with `--ast-json --ast-json-source-info --single-unit`. It does not import Python `pyslang` bindings. Use `--slang-executable PATH` to supply the compiler directly; otherwise it locates `slang.exe` beside the Yosys executable configured in `data/input.json`. Yosys itself is not invoked. OSS CAD Suite bin/lib DLL paths are configured on Windows.

Outputs beside `sources.f`:

- `ast_source.json`: elaborated AST with source file, line, column, and expression ranges where Slang supplies them.
- `ast_source.log`: combined compiler diagnostics.
- `ast_source.context.json`: compilation directory, input file list, top, compiler path, source hashes and AST hash for source selection/freshness checks.

Use `--output PATH` to override the JSON destination. Input paths use the shell cwd; entries inside the file list resolve against its containing directory. Source files should remain unchanged during export. A successful valid JSON export replaces the destination. Failed compilations preserve prior JSON and retain diagnostics. Not every generated AST node has a location.

This directory deliberately has no `__init__.py` so it does not shadow the installed `pyslang` bindings.

## Trace RTL in the terminal

See [RTL source trace usage and implementation](../rtl_source_trace/README.md).

```powershell
.\venv\Scripts\python.exe -m rtl_source_trace --ast Design/test_designs/sequential/DFF/yosys_file/ast_source.json --instance dff_example --signal-name q
```

Select numbered connections to navigate. Use `forward` / `backward`, `b`, `r`, `source N`, and `q`. The Slang source backend runs fully in the terminal and is independent of the existing Yosys structural backend.

Reference: [SystemVerilog Slang command options](https://www.sv-lang.com/command-line-ref.html).


## Complete exporter options

Run from `C:\Bhuvanesh\formal_tool\dynamic_rtl_trace`:

```powershell
# Help
.\venv\Scripts\python.exe pyslang/dump_ast.py --help

# Default output beside the input file list
.\venv\Scripts\python.exe pyslang/dump_ast.py --sources Design/test_designs/sequential/DFF/yosys_file/sources.f --top dff_example

# Custom JSON output (also writes dff_ast.log and dff_ast.context.json)
.\venv\Scripts\python.exe pyslang/dump_ast.py --sources Design/test_designs/sequential/DFF/yosys_file/sources.f --top dff_example --output logs/dff_ast.json

# Explicit standalone compiler; replace this example path with your installation
.\venv\Scripts\python.exe pyslang/dump_ast.py --slang-executable 'C:/tools/oss-cad-suite/bin/slang.exe' --sources Design/test_designs/sequential/DFF/yosys_file/sources.f --top dff_example --output logs/dff_ast.json

# Tracked repository fixture, without needing an existing Yosys output directory
.\venv\Scripts\python.exe pyslang/dump_ast.py --sources tests/rtl_trace/sources.f --top trace_top --output logs/example_ast.json
```

| Option | Meaning / default |
| --- | --- |
| `-h`, `--help` | Print help and exit |
| `--sources PATH` | Required existing Slang-compatible file list |
| `--top NAME` | Elaboration top; omitted means Slang's default top discovery |
| `--output PATH` | JSON destination; default `ast_source.json` beside the file list |
| `--slang-executable PATH` | Standalone SystemVerilog compiler; default is the sibling `slang.exe` of configured Yosys |

Put include directories, macros and other compilation settings in the file list;
this wrapper does not expose separate `--define`, `--include` or parameter flags.
Keep the JSON and its `.context.json` sidecar together when tracing. Regenerate
after source or compilation-setting edits. The recorded compilation cwd resolves
relative source paths even when the JSON destination is under `logs/`.

For **every tracing startup option, interactive command, JSON export and example**,
see [the CLI command reference](../rtl_source_trace/README.md#complete-cli-command-reference).
