# Dynamic RTL trace

Two workflows share the design inputs and can run independently or use RTL/schematic cross-probing:

- **RTL tracing:** Slang AST export, disk-backed indexing, and source/dependency reports.
- **Schematic:** Yosys netlist generation and interactive signal navigation.

## RTL ↔ schematic navigation

Start the schematic at the exact signal selected by RTL file, line and column:

```bash
./venv/bin/python main.py --config data/input.json --no-ast --schematic-from-rtl \
  --rerun-ast --rerun-schematic \
  --source-file Design/test_designs/sequential/DFF/rtl/dff.sv \
  --source-line 13 --source-column 18 --module dff_example \
  --source-instance top_module_dff.u_dff --direction forward
```

This selects `a` in `q <= a;` and starts at `top_module_dff.u_dff.a`. Use
connection numbers to continue tracing, and `backward`, `forward`, `bits 2`, or
`signal` to change tracing settings. After generating the files once, replace
the two `--rerun-*` switches with `--no-rerun-ast --no-rerun-schematic` to reuse them.
Use the equivalent Python executable from your virtual environment on Windows.

Inside the schematic CLI:

```text
rtl                         Show the current signal's RTL declaration/assignments
rtl cell 1                  Show the numbered structural cell's source operation
rtl cell INSTANCE:cell:NAME  Inspect a displayed cell, including a generated gate
trace-rtl "path/file.sv" 13 18 top_module_dff.u_dff
```

`trace-rtl` starts a new structural trace from another RTL location, keeping the
current direction and resetting navigation history. `rtl` displays source
locations and local source text without changing the trace. Constant bit/range
selections are retained; repeated instances and multiple aliases require a choice
or an explicit `--source-instance` / `--source-scope` filter. Dynamic selects and
synthesized entities are reported with their mapping limits.

`--no-ast` skips the independent RTL dependency report. An explicit source jump
still needs an AST for symbol identity. Normal name-based schematic startup is
unchanged and does not require an AST. See [cross-probing usage and API](cross_probe/README.md)
for configuration, source-map rules and limitations.

## Start

Run from the project root:

```powershell
cd C:\Bhuvanesh\formal_tool\dynamic_rtl_trace
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## OSS CAD Suite environment on Windows

Yosys generation and Slang AST generation use the shared `tool_environment.py`
helper. It calls the installed suite's `environment.bat` in a child CMD process
and captures its environment, including DLL paths, certificates, and tool
settings. Activation is cached once per suite installation per Python process;
both generators reuse it. The application's Python environment is not modified.

Tool paths still come from `tools.yosys` and optional `tools.slang`. The helper
finds `environment.bat` at the suite root above `bin`, so no additional config
or manual `PATH` / `YOSYSHQ_ROOT` setup is needed. An inherited `YOSYSHQ_ROOT`
is removed from the activation subprocess so the selected suite can discover
its own root. Activation errors stop generation. The vendor batch file may
refresh its GTK loader cache during activation.

On non-Windows systems, or for standalone executables without a suite
`environment.bat`, tools inherit the current environment. Configure those
installations in the calling shell as needed.

Verify activation handling with:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Simple config structure

`data/input.json` has four sections:

```json
{
    "design": {
        "workspace": "Design/test_designs/sequential/DFF/rtl",
        "output_dir": "Design/test_designs/sequential/DFF/yosys_file"
    },
    "tools": {
        "yosys": "C:/path/to/oss-cad-suite/bin/yosys.exe"
    },
    "rtl_trace": {
        "enabled": true,
        "rerun": false,
        "direction": "backward",
        "select": {
            "file": "Design/test_designs/sequential/DFF/rtl/dff.sv",
            "line": 14,
            "column": 13,
            "module": "dff_example"
        }
    },
    "schematic": {
        "enabled": false,
        "rerun": false,
        "direction": "forward",
        "select": {"module": "top_module_dff", "signal": "a"}
    }
}
```

The example above illustrates RTL-only operation; the checked-in config preserves
its existing workflow enable settings and selections. Tool paths are machine-specific.

| Section | Purpose |
| --- | --- |
| `design` | Source workspace, optional elaboration top and output directory |
| `tools` | Yosys executable and optional `slang` executable |
| `rtl_trace` | AST enable/rerun controls, direction and one RTL selector |
| `schematic` | Netlist enable/rerun controls, direction, schematic selector and optional view |

Omit optional fields instead of filling them with null. The old flat format is
replaced by this format. Workflow settings and selectors no longer leak into each
other. The same module can be selected differently in each workflow.

`enabled` runs that workflow. `rerun` regenerates its JSON; false reuses an existing
file. A disabled workflow does not regenerate for ordinary independent operation.
Explicit cross-probing can load/generate the AST using `rtl_trace` settings even
when its separate report is disabled.
Missing JSON produces an error instead of silently regenerating.

## Top selection

Set `design.top` in the config or override it with `--top MODULE`. The same top
is passed to standalone Slang and Yosys. CLI takes precedence over config.

```powershell
python main.py --config data/input.json --top top_module_dff --ast --rerun-ast --no-schematic
```

If top is omitted from both CLI and config, Slang discovers root modules and
Yosys uses `hierarchy -auto-top`. Top selection affects regeneration only; it
does not change an existing reused AST or netlist. The checked-in configs select
`top_module_dff` and `top_earlgrey` respectively.

## Run commands

```powershell
# Run the workflows exactly as configured
python main.py --config data/input.json
# Generate AST and query q, without schematic processing
python main.py --config data/input.json --ast --rerun-ast --no-schematic --source-file Design/test_designs/sequential/DFF/rtl/dff.sv --source-line 14 --source-column 13 --module dff_example --direction backward
# Reuse AST and query q
python main.py --config data/input.json --ast --no-rerun-ast --no-schematic --source-file Design/test_designs/sequential/DFF/rtl/dff.sv --source-line 14 --source-column 13 --module dff_example --direction backward
# Generate netlist and start schematic navigation
python main.py --config data/input.json --no-ast --schematic --rerun-schematic
# Reuse netlist and start schematic navigation
python main.py --config data/input.json --no-ast --schematic --no-rerun-schematic
# Regenerate both JSON files using each workflow's configured selector/direction
python main.py --config data/input.json --ast --schematic --rerun-ast --rerun-schematic
```

CLI flags override config. `--module` and `--direction` apply to both workflows
when both are enabled. `--signal-name` affects only schematic selection.
Source-location flags also select the schematic root with `--schematic-from-rtl`.
`--bit-range` affects the schematic and overrides a cursor-inferred bit selection.

Use `--output-dir PATH` for the shared output override. The old `--yosys-output`
flag and positional `yosys=true` / `yosys=false` controls have been removed.

## RTL source selection: file, line and column are required

Every enabled RTL query requires this `rtl_trace.select` structure:

```json
{
    "file": "Design/test_designs/sequential/DFF/rtl/dff.sv",
    "line": 14,
    "column": 13,
    "module": "dff_example"
}
```

File, line and column are mandatory. Lines and columns are one-based. Module is an optional filter. Instance and scope are detected by the backend.
Module plus location is sufficient; repeated instances receive separate reports.
You do not need to provide instance/scope. Direction belongs to `rtl_trace.direction`. Name-only, numeric-index-only and
empty selectors are no longer accepted for enabled RTL tracing. Schematic
selection still uses its own module and signal settings.

```powershell
python main.py --config data/input.json --ast --no-schematic --source-file Design/test_designs/sequential/DFF/rtl/dff.sv --source-line 14 --source-column 13 --module dff_example --direction backward
```

CLI file/line/column override the corresponding config fields. If RTL tracing is
disabled, no source selector is required. The current config selects the top-level
DFF input `a` at line 21, column 24; the command above selects `q` in `q <= a;`.

Load an export made elsewhere without compiling RTL:

```powershell
python main.py --ast-file C:/exports/ast_source.json --no-schematic --source-file C:/original/rtl/dff.sv --source-line 14 --source-column 13 --module dff_example
```

Use `rtl_trace.ast_file` in config to load an existing AST.
Relative exported source paths resolve from the AST directory. RTL reports include
filename, declaration line/column, IDs, and direct dependency assignment locations.
IDs remain output metadata; `--source-index` has been removed. Dependencies are
conservative at whole-signal level. Interactive multistep RTL navigation is pending.

## Outputs and large ASTs

The default output directory contains `sources.f`, `ast_source.json`,
`ast_source.log`, `netlist.ys`, `netlist.json`, and `gate_stats.txt`, depending on
which generation workflows run. If output_dir is omitted, it defaults to the
workspace parent's `yosys_file` directory.

AST JSON is streamed through `ijson` into `.ijson_cache/ast_*.sqlite`; instance
bodies remain lazy. The same database holds hierarchy, declaration, assignment
and dependency indexes. Cache signatures use file path, size and timestamps;
reuse does not check current RTL freshness. First imports need extra time/disk
space. Slang compilation/export memory is unaffected by Python streaming.

For standalone netlist generation without navigation:

```powershell
python generate_netlist.py --rtl-workspace Design/test_designs/sequential/DFF/rtl
```

Optional flags are `--output-dir` and `--yosys-executable`. Standalone Slang defaults
to the executable beside Yosys unless `tools.slang` or `--slang-executable` overrides it.

## Schematic navigation

Use a connection number to continue, `bits 3` / `bits 3:0` / `bits all` to select
bits, `signal` for whole signals, `forward` / `backward` to change direction,
`b` for back, `r` for root, and `q` to quit. The CLI prints numbered paths.
Schematic tests capture both readable paths and trace graphs under `testing_env/schematic`.

## RTL backend layout

`rtl_trace` is organized into `generation/`, `loading/`, `indexing/` and `cli/`.
Shared records remain in `models.py`. Public imports use
`from rtl_trace import AstIndex, RtlTraceAst, RtlSignalQuery`.
See the [RTL backend guide](rtl_trace/README.md#folder-structure) for the file tree.

## References

- [Config fields and selection examples](data/README.md)
- [RTL AST techniques, worked examples and APIs](rtl_trace/README.md)
- [Yosys netlist backend](rtl_netlist/README.md)
- [Scripted graph harness](testing_env/README.md)

```powershell
python main.py --help
python testing_env/schematic/scripts/run_graph_tests.py --all
```

Graph test-case `arguments` remain supported through a dedicated adapter. Harness
comparisons require approved expected JSON and Yosys for regenerating cases.
