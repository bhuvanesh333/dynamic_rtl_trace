# RTL ↔ schematic cross-probing

`CrossProbeResolver` joins the disk-backed Slang semantic index to the Yosys
instance/netname index. Tracing remains owned by the existing RTL and schematic
backends. Source inspection does not mutate the active trace.

```mermaid
flowchart LR
  R[RTL file, line, column] --> A[Elaborated instance, scope, signal, bits]
  A --> M[Shared source resolver]
  M --> S[Schematic starting selection]
  S --> N[Forward/backward and signal/bit navigation]
  N --> M
  M --> L[RTL declaration, assignments or source operation]
```

## Start from RTL

From the project root, the DFF example's line 13, column 18 selects the RHS `a`:

```bash
./venv/bin/python main.py --config data/input.json --no-ast --schematic-from-rtl \
  --rerun-ast --rerun-schematic \
  --source-file Design/test_designs/sequential/DFF/rtl/dff.sv \
  --source-line 13 --source-column 18 --module dff_example \
  --source-instance top_module_dff.u_dff --direction forward
```

Use `--no-rerun-ast --no-rerun-schematic` on subsequent runs with unchanged exports.
`--source-instance` is optional when exactly one candidate exists. If a source
definition is instantiated multiple times, choose a displayed instance or supply
that filter; `--module` alone does not distinguish two instances of one module.
`--source-scope` can distinguish generated scopes such as `top.g[1]`. Filters
must agree with each other and with the selected source location.

The equivalent grouped configuration is `schematic.from_rtl: true` plus
`rtl_trace.select.file/line/column`. Manual schematic module/signal selectors are
ignored in this mode. `schematic.select.bits` / `--bit-range` is an optional
explicit RTL-index range overriding the cursor selection.

`rtl_trace.enabled` controls the separate dependency report. Cross-probing still
needs its AST, so `--no-ast` can be combined with `--schematic-from-rtl` to enter
the schematic directly. Regeneration follows `rtl_trace.rerun`; a missing AST is
an error unless regeneration is requested. AST/netlist tops, parameters and
source revisions must match; do not reuse an export from a different elaboration.

## Return to source and jump again

```text
rtl
rtl cell 1
rtl cell "top.u_dff:cell:$driver$q"
trace-rtl "Design/test_designs/sequential/DFF/rtl/dff.sv" 13 13 top_module_dff.u_dff
```

- `rtl` displays source locations and the corresponding source line for the
  current signal. With an AST, this includes its declaration and indexed writes.
  Without an AST, preserved netlist `src` metadata is still usable.
- `rtl cell N` uses the numbered **traversed-cell** list, not connection numbers.
  A displayed full cell ID can also be used, including an internal generated
  gate ID copied from a connection path. Quote IDs or filenames containing spaces.
- `trace-rtl FILE LINE COLUMN [INSTANCE]` selects another RTL location in the same
  session and starts a new structural trace in the current direction. It resets
  history and active gate views after successful resolution. A rejected or
  cancelled jump leaves the current graph, history and selection intact.

For Windows interactive paths, use quoted forward slashes (`"C:/rtl/Block.sv"`),
since the interactive command parser uses shell-style quoting. Source filenames
and instance/cell IDs retain their case. Printed locations can be opened in an
editor; the CLI displays source context and does not launch or control an editor.

## Mapping rules and limits

1. Resolve the cursor to Slang symbols while retaining instance and scope identity.
   A declaration cursor or ordinary reference selects the whole symbol. A fixed
   element/range select retains its actual RTL indices, including nonzero,
   ascending and negative packed ranges. Clicking the index variable in `a[i]`
   selects `i`; clicking `a` selects the bus.
2. Match only within that exact netlist instance: preserved scoped name first,
   then explicit `hdlname` aliases, then exact declaration-source metadata. No
   basename-only file match or unqualified sibling-instance fallback is used.
   Multiple matching aliases remain choices instead of selecting an arbitrary one.
3. Translate selected RTL indices into netlist indices using proven packed
   declaration positions. Alias offsets may differ. Width mismatches or missing
   layouts reject an exact bit mapping; optimized-away symbols report no mapping.
4. Dynamic, nested, multidimensional or conversion-dependent selects do not have
   guessed fixed bits. The resolver explicitly reports whole-signal fallback;
   use `--bit-range` to choose a known range when a single packed layout is
   available. For multidimensional/unpacked layouts, select a preserved
   scalar/packed symbol for exact bit tracing instead of assuming flat indices.
5. Reverse signal mapping uses AST declarations/assignments when available, then
   netlist source metadata. Cells report preserved operation/instantiation spans.
   If a cell lacks a source span, AST assignments of directly connected output
   aliases can be shown as context, explicitly labelled **not a unique operator**.
6. Gate-view cells, port bridges and temporary wires carry an originating
   structural cell ID. Their reverse mapping reports that source operation, never
   an invented one-to-one RTL gate or wire. Missing source information is reported
   explicitly. A source span may describe an entire always block or operation.

The source map supplies identity and provenance. Structural bit dependencies
retain the schematic backend's existing conservative policy for arithmetic and
dynamic operators; cross-probing does not add functional simulation semantics.

## Python API

```python
from cross_probe import CrossProbeResolver

# parser is an open NetlistJsonParser; query is an open RtlSignalQuery.
resolver = CrossProbeResolver(parser, query)
choices = resolver.from_source("/project/rtl/design.sv", 13, 18, instance="top.u_a")
# Inspect choices.targets / choices.issues, and let the caller choose ambiguity.
selection = choices.targets[0].selection  # only after establishing one match
graph = parser.start_trace(selection, "forward")
paths = parser.trace(graph, selection, "forward")
source = resolver.signal_sources(selection, graph)
cell_source = resolver.cell_sources("top:cell:u_a", graph)
```

`ProbeTarget` retains the RTL symbol, RTL bits, netlist selection and mapping
method. `SourceResult` returns typed source references, optional RTL bit labels
and mapping notes for use by a future editor/UI. Compiler-relative netlist paths
resolve from the netlist JSON directory; AST paths resolve from the AST JSON
directory. Foreign Windows paths remain foreign when source files are unavailable.

## Validation

```bash
./venv/bin/python -m unittest discover -s tests -v
```

The focused tests cover repeated instances, cursor bit/range selection, aliases
with different indices, missing mappings, reverse declarations/assignments,
generated-gate provenance and unchanged state after rejected jumps. When the
configured Slang and Yosys executables are available, compiler/CLI tests also
exercise actual source-to-schematic round trips, generated scopes and packed
range orientations in temporary workspaces.
