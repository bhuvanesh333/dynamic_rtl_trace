# Input configuration

Each file has four sections and an optional `rtl_to_schematic` routing flag.
Shared inputs appear once; each workflow owns its selection, direction, enable
switch and regeneration switch.

```json
{
    "rtl_to_schematic": false,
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

### RTL location to schematic: on/off

Set the top-level flag:

```json
"rtl_to_schematic": true
```

- `false` (default): run the normal workflows selected by their `enabled` flags.
  For RTL reports only, enable `rtl_trace` and disable `schematic`.
- `true`: resolve `rtl_trace.select.file`, `line`, and `column`, map the original
  selected signal to the netlist, then open the existing schematic CLI navigator
  at that signal. This mode runs AST lookup and schematic navigation regardless
  of either workflow's `enabled` flag. It does not print an RTL dependency report
  or jump directly to the next driver/load.

In source-to-schematic mode, `rtl_trace.direction` selects the initial direction.
`rtl_trace.select.module` remains an optional source filter. Multiple source
matches are listed for a numbered choice; `q` cancels. `schematic.select.module`
and `signal` are ignored and can be omitted. Optional `schematic.select.bits`
still selects a starting bit range. Both workflows retain their own `rerun`
settings; the mode switch does not force JSON regeneration.

```powershell
# Override the config to navigate from its RTL source location
python main.py --config data/input.json --rtl-to-schematic
# Regenerate both exports before navigating from the selected location
python main.py --config data/input.json --rtl-to-schematic --rerun-ast --rerun-schematic
# Turn source-to-schematic off and run only the existing RTL report
python main.py --config data/input.json --no-rtl-to-schematic --ast --no-schematic
```

The AST and netlist must describe the same RTL revision, top, includes and
defines. Regenerate both after changing those inputs. The mapper requires the
same instance hierarchy and uses scoped signal names or preserved `hdlname`
metadata. Where available, declaration source locations must agree. Missing or
ambiguous mappings produce an error instead of selecting another signal with
the same name. Source-location agreement alone does not prove export freshness.

`design.workspace` is required in this mode. Without regeneration, both the AST
and `design.output_dir/netlist.json` must already exist. `rtl_trace.ast_file`
can still select an external AST when `rtl_trace.rerun` is false.

Both workflows use `enabled`, `rerun`, `direction`, and `select`:

- `enabled: false`: skip that workflow when `rtl_to_schematic` is false.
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
line and column must be positive one-based integers. `module` is an optional filter. Instance and scope are detected automatically. The selected direction stays in `rtl_trace.direction`.
The AST must match the source revision. Declarations and indexed signal references
can be selected. Module plus location is sufficient: if a module has repeated
instances, the CLI prints a separate report for every matching instance. You do
not need to supply instance or scope.

`input.json` preserves its original input `a` selection using line 21, column 24
in the top-level DFF module. `opentitan_input.json` includes `adc_rsp_i`'s source
location (line 162, column 39), but RTL tracing remains disabled there.

Signal-name-only, source-index-only, and empty RTL selectors are no longer accepted
when enabled. Schematic selection continues to use module and signal names.
When RTL tracing is disabled and `rtl_to_schematic` is false, its source selector is not required.

Optional `rtl_trace.ast_file` selects an existing AST and requires rerun false.
Relative source filenames inside the AST resolve from the AST JSON directory.

### Schematic selector

```json
{"module": "top_module_dff", "signal": "a", "bits": "3:0"}
```

Place it inside `schematic.select`. Module and signal are required only for the
standalone schematic workflow (`rtl_to_schematic: false`). Omit bits for
whole-signal navigation. The CLI always prints numbered paths.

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
selection. Source location arguments also select the schematic root when
`rtl_to_schematic` is true. `--bit-range` affects only schematic processing.

The old flat JSON format and `--yosys-output` flag were removed. Graph-harness
case files remain accepted via their dedicated `arguments` adapter.
