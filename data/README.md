# Input configuration

Each file has four sections. Shared inputs appear once; each workflow owns its
selection, direction, enable switch and regeneration switch.

```json
{
    "design": {
        "workspace": "Design/test_designs/sequential/DFF/rtl",
        "output_dir": "Design/test_designs/sequential/DFF/yosys_file"
    },
    "tools": {"yosys": "C:/tools/oss-cad-suite/bin/yosys.exe"},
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

Replace the tool path with your installation. `input.json` is the DFF example;
`opentitan_input.json` selects OpenTitan and keeps RTL tracing disabled by default.
Existing RTL/compiler errors can still prevent generation.

## Shared settings

| Field | Meaning |
| --- | --- |
| `design.workspace` | RTL source directory |
| `design.top` | Optional elaboration top; CLI `--top` overrides it |
| `design.output_dir` | Shared output directory; defaults to workspace parent / yosys_file |
| `tools.yosys` | Yosys executable |
| `tools.slang` | Optional standalone Slang executable; otherwise sibling of Yosys |

Paths are relative to the shell working directory, not the config's directory.
Standalone generators use `data/input.json`'s `tools.yosys` if no executable is supplied.

## Top selection

Optional `design.top` selects the elaboration root for both Slang and Yosys.
Override it with `--top MODULE`. The example configs use `top_module_dff` and
`top_earlgrey`. To enable auto-detection, omit top from both config and CLI;
Slang discovers roots and Yosys runs `hierarchy -auto-top`. Changing top requires
regeneration to affect the JSON files.

## Workflow settings

Both workflows use `enabled`, `rerun`, `direction`, and `select`:

- `enabled: false`: skip that workflow entirely.
- `enabled: true, rerun: true`: regenerate JSON, then query/navigate.
- `enabled: true, rerun: false`: load existing JSON, then query/navigate.

RTL defaults to backward direction; schematic defaults to forward. Regeneration
defaults to false. Both workflows default to enabled if their setting is omitted.
CLI flags override config; there are no old `ast`, `rtl`, or `yosys` config sections
and no shared top-level module/signal/direction fields.

### RTL selector: mandatory source location

Every enabled RTL workflow requires `file`, `line`, and `column`:

```json
{
    "file": "Design/test_designs/sequential/DFF/rtl/dff.sv",
    "line": 14,
    "column": 13,
    "module": "dff_example"
}
```

Place this inside `rtl_trace.select`. All three location fields are compulsory;
line and column must be positive one-based integers. `module` is an optional filter.
Optional `instance` and `scope` filters select a specific elaborated instance or
generated declaration scope; CLI equivalents are `--source-instance` and
`--source-scope`. The selected direction stays in `rtl_trace.direction`.
The AST must match the source revision. Declarations and indexed signal references
can be selected. Module plus location is sufficient: if a module has repeated
instances, the CLI prints a separate report for every matching instance. You do
not need to supply instance or scope.

`input.json` preserves its original input `a` selection using line 21, column 24
in the top-level DFF module. `opentitan_input.json` includes `adc_rsp_i`'s source
location (line 162, column 39), but RTL tracing remains disabled there.

Signal-name-only, source-index-only, and empty RTL selectors are no longer accepted
when enabled. Schematic selection continues to use module and signal names.
When RTL tracing is disabled, its source selector is not required unless
`schematic.from_rtl` is enabled.

Optional `rtl_trace.ast_file` selects an existing AST and requires rerun false.
Relative source filenames inside the AST resolve from the AST JSON directory.

### Schematic selector

```json
{"module": "top_module_dff", "signal": "a", "bits": "3:0"}
```

Place it inside `schematic.select`. Omit bits for whole-signal navigation. The
CLI always prints numbered paths. These settings do not change RTL source queries.

Set `schematic.from_rtl: true` (CLI `--schematic-from-rtl`) to resolve the RTL
source selector into the starting schematic signal. In this mode `select.module`
and `select.signal` are not required and are ignored if retained from a manual
configuration. `select.bits`, when supplied, overrides inferred source bits.
Both JSON exports must come from the same design revision, top and parameters.

```json
{
    "rtl_trace": {
        "enabled": false,
        "rerun": false,
        "select": {
            "file": "Design/test_designs/sequential/DFF/rtl/dff.sv",
            "line": 13,
            "column": 18,
            "instance": "top_module_dff.u_dff"
        }
    },
    "schematic": {
        "enabled": true,
        "from_rtl": true,
        "rerun": false,
        "direction": "forward",
        "select": {}
    }
}
```

This fragment supplements the existing `design` and `tools` sections. Source
navigation loads an existing AST or regenerates it when `rtl_trace.rerun` is true;
disabling the independent RTL report does not disable explicitly requested
cross-probing. `--no-schematic-from-rtl` restores manual name-based startup.

## Run

```powershell
# Run configured workflows
python main.py --config data/input.json
# Generate AST only
python main.py --config data/input.json --ast --rerun-ast --no-schematic
# Reuse AST only
python main.py --config data/input.json --ast --no-rerun-ast --no-schematic
# Generate schematic netlist only, then navigate
python main.py --config data/input.json --no-ast --schematic --rerun-schematic
# Reuse schematic netlist
python main.py --config data/input.json --no-ast --schematic --no-rerun-schematic
```

`--output-dir` overrides the shared output directory. CLI `--module`,
`--direction` apply to both workflows. `--signal-name` affects only schematic
selection. Source location arguments also affect schematic startup when
`--schematic-from-rtl` is enabled. `--bit-range` affects only schematic processing.

The old flat JSON format and `--yosys-output` flag were removed. Graph-harness
case files remain accepted via their dedicated `arguments` adapter.
