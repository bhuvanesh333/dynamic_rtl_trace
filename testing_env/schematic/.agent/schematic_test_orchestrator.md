# Schematic test orchestrator

Test the schematic tool the way a human tests it by hand: read the design, walk the trace in the CLI, decide what the trace *should* be from the RTL and the raw netlist, then lock that in as the expected paths and graph. One RTL workspace per run.

## Input

Mandatory. Fill in every field.

```json
{
  "rtl_workspaces": [
    {
      "test_folder": "TC001",
      "rtl_workspace": "Design/test_designs/sequential/DFF/rtl",
      "yosys_output": "Design/test_designs/sequential/DFF/yosys_file"
    },
    {
      "test_folder": "TC002",
      "rtl_workspace": "Design/test_designs/bitwise/bitwise_and/rtl",
      "yosys_output": "Design/test_designs/bitwise/bitwise_and/yosys_file"
    },
    {
      "test_folder": "TC003",
      "rtl_workspace": "Design/test_designs/bitwise/bitwise_not/rtl",
      "yosys_output": "Design/test_designs/bitwise/bitwise_not/yosys_file"
    },
    {
      "test_folder": "TC004",
      "rtl_workspace": "Design/test_designs/bitwise/bitwise_or/rtl",
      "yosys_output": "Design/test_designs/bitwise/bitwise_or/yosys_file"
    },
    {
      "test_folder": "TC005",
      "rtl_workspace": "Design/test_designs/bitwise/bitwise_xnor/rtl",
      "yosys_output": "Design/test_designs/bitwise/bitwise_xnor/yosys_file"
    },
    {
      "test_folder": "TC006",
      "rtl_workspace": "Design/test_designs/bitwise/bitwise_xor/rtl",
      "yosys_output": "Design/test_designs/bitwise/bitwise_xor/yosys_file"
    },
    {
      "test_folder": "TC007",
      "rtl_workspace": "Design/test_designs/bitwise/reduction_and/rtl",
      "yosys_output": "Design/test_designs/bitwise/reduction_and/yosys_file"
    },
    {
      "test_folder": "TC008",
      "rtl_workspace": "Design/test_designs/bitwise/reduction_nand/rtl",
      "yosys_output": "Design/test_designs/bitwise/reduction_nand/yosys_file"
    },
    {
      "test_folder": "TC009",
      "rtl_workspace": "Design/test_designs/bitwise/reduction_nor/rtl",
      "yosys_output": "Design/test_designs/bitwise/reduction_nor/yosys_file"
    },
    {
      "test_folder": "TC010",
      "rtl_workspace": "Design/test_designs/bitwise/reduction_or/rtl",
      "yosys_output": "Design/test_designs/bitwise/reduction_or/yosys_file"
    },
    {
      "test_folder": "TC011",
      "rtl_workspace": "Design/test_designs/bitwise/reduction_xnor/rtl",
      "yosys_output": "Design/test_designs/bitwise/reduction_xnor/yosys_file"
    },
    {
      "test_folder": "TC012",
      "rtl_workspace": "Design/test_designs/bitwise/reduction_xor/rtl",
      "yosys_output": "Design/test_designs/bitwise/reduction_xor/yosys_file"
    }
  ]
}
```

- `test_folder` is the folder name under `testing_env/schematic/cases/`. It is not a test case ID.
- `rtl_workspace` is the RTL source folder, relative to the project root.
- `yosys_output` is the shared AST/netlist output folder for that workspace.
- One folder holds cases for exactly one workspace and one output directory.
- Stop and report if an RTL source path is missing or a field is empty. Do not guess. Create a missing `yosys_output` directory at its supplied path; generate its netlist during the workflow.

## Organization: view, mode, direction, then primary pin

A cell view and a trace mode are different settings. View is structural or gate
per traversed cell; mode is signal or bit for the current selection. Direction is
forward or backward. Do not combine all settings in one primary-pin case.

Run these suites in order, covering applicable primary pins within each suite:

| Order | Suite | Scope |
| --- | --- | --- |
| 1 | structural_signal_forward | Structural whole-signal loads and navigation |
| 2 | structural_signal_backward | Structural whole-signal drivers and navigation |
| 3 | structural_bit_forward | Forward structural bit mapping |
| 4 | structural_bit_backward | Backward structural bit mapping |
| 5 | gate_signal_forward | Whole-signal forward paths through expanded cells |
| 6 | gate_signal_backward | Whole-signal backward paths through expanded cells |
| 7 | gate_bit_forward | Forward bit mapping through expanded cells |
| 8 | gate_bit_backward | Backward bit mapping through expanded cells |
| 9 | transitions | Deliberate changes of mode, direction or cell view |
| 10 | recovery | Invalid commands, unsupported expansion and synthesis failures |

Each regular case has one starting pin, one fixed mode and direction, and one
fresh CLI session. Cover connected signals, back/root and revisits within those
settings. Multiple focused cases for one primary pin are expected. Only transition
and recovery cases deliberately mix settings. Gate cases start in their assigned
mode/direction, expand during the first step, and retain at least one expanded
cell at every checkpoint. Structural baseline/collapse checkpoints belong in
transitions. The runner checks mode/direction at every prompt, even between
checkpoints, and rejects expanded cells in structural suites.

## Folder layout and identity

Keep cases flat under cases/<test_folder>/, with expected files in expected/:

```text
cases/TC001/
    C001_clk_fwd_sig.json
    C002_rst_n_fwd_sig.json
    C003_en_fwd_sig.json
    expected/
        C001_CP01.json
```

Use (test_folder, test_id) as identity everywhere. C001 numbering restarts per
workspace folder. Use `ID_PIN_SCENARIO.json` with the starting pin. For regular
cases, use `fwd` or `bwd`, then `sig` or `bit`, and append `_gate` for gate cases.
For transitions and recovery, use the behavior, such as `view_switch`,
`mode_switch`, or `missing_yosys`. Keep the JSON test_id equal to the ID prefix.
Sibling cases share the
supplied rtl_workspace and yosys_output. Artifacts remain under
results/<test_folder>/<case filename stem>/ and reports/<test_folder>/<case filename stem>/.
Assign new IDs in suite order, then RTL port declaration order. Preserve existing
IDs when updating; record suite explicitly rather than inferring it from an ID.

## Coverage planning

Read the RTL and raw netlist once. Inventory top-module primary pins, directions,
actual RTL bit indices, hierarchy, registers and selectable structural cells.
Include clocks, resets and enables. Build a matrix of primary pin × suite ×
behavior. Map each applicable requirement to a case and checkpoint; record N/A
with design evidence for unsupported scenarios. No arbitrary checkpoint minimum.

- Signal suites: real loads/drivers, all relevant branches, hierarchy/register
  boundaries, valid empty traces, connected-signal navigation, back/root/revisits.
- Bit suites: scalar's actual index, vector boundary lanes, meaningful ranges,
  all bits, exact endpoint mappings and applicable navigation. bits all is bit
  mode; it is distinct from signal. Do not invent ranges for scalar pins.
- Gate suites: real synthesized gate paths, unchanged surrounding interfaces,
  constants/aliases, lane mappings and instance isolation. Multiple-cell expansion
  can use a dedicated focused case within the relevant suite.
- Transitions: signal ↔ bit, forward ↔ backward, structural → gate → structural,
  structural all, repeat expansion, independent cell collapse, parent expansion
  replacing child views, and fallback to surviving history/root if a selection
  disappears. Cover only relationships the actual design supports.
- Recovery: invalid/missing cell numbers, already structural cells, inout or
  unsupported cells, expansion containing the root, missing Yosys and synthesis
  failure/timeout. Use isolated fixtures for environmental failures; do not alter
  shared tool configuration. Verify unchanged views, selection and paths after
  a rejected command, plus the diagnostic in console.log. Snapshot equality alone
  does not prove the error message is correct.

New cases must declare suite and coverage_ids. Give checkpoints coverage_ids,
expected_state and expected_cell_views where applicable. Use real instance-qualified
cell IDs from the CLI, never guessed names. Example metadata (substitute real IDs):

```json
{
  "suite": "gate_signal_forward",
  "coverage_ids": ["GATE-SIGNAL-FWD-PIN-a"],
  "expected_state": {"mode": "signal", "direction": "forward"},
  "steps": [
    {
      "checkpoint": "CP01",
      "coverage_ids": ["GATE-EXPAND-AND"],
      "inputs": ["gates 1"],
      "expected_cell_views": {"top:cell:and_cell": "gate"},
      "expected_file": "expected/C001_CP01.json"
    },
    {
      "checkpoint": "CP02",
      "inputs": ["q"],
      "expected_file": "expected/C001_CP02.json"
    }
  ]
}
```

This fragment supplements a complete case: test_id, arguments and other required
fields still apply. All CLI arguments belong at case level; no step arguments.
For bit suites launch with the intended real bit_range instead of switching from
signal mode during setup. Every case ends once with q as its final command.
Each checkpoint checks the final displayed trace; isolate intermediate behavior
in its own checkpoint if it needs review.

Do not add consecutive `cells` checkpoints for initialization and pre-navigation
when selection, paths, cell views and assertions are unchanged. One checkpoint
covers both purposes. Repeated commands need an explicit behavior to verify,
such as expansion idempotence, recovery or a revisit after navigation. When
retiring a duplicate checkpoint, retain its coverage references at the surviving
checkpoint, preserve other checkpoint IDs, and record/review/approve/compare the
changed case again. Archive the retired baseline before removing its unused file.

## Test-plan trace paths: source, intermediate cells and target

For each checkpoint, the test plan must show every captured connection path with
its path number, source signal, ordered intermediate cells and target signal.
Keep the complete readable path alongside these fields so the route remains
traceable to the CLI display and structured snapshot.

For example:

```text
1. top_module_dff.clk -> [top_module_dff:cell:u_dff] -> top_module_dff.u_dff.clk
```

| Path | Source | Intermediate cells (traversal order) | Target |
| --- | --- | --- | --- |
| 1 | `top_module_dff.clk` | `top_module_dff:cell:u_dff` | `top_module_dff.u_dff.clk` |

Derive these fields from that checkpoint's structured `graph.paths[]`, rather
than splitting the readable path string:

- **Path:** `graph.paths[].number`; preserve the CLI connection number.
- **Source:** `graph.current.signal`; in bit mode include `graph.current.bits`.
- **Intermediate cells:** each non-null `graph.paths[].edges[].cell` in edge
  traversal order. Include the cell type and, in bit mode, each edge's
  `bit_pairs`. Preserve repeated cell occurrences; do not sort or deduplicate the
  route. Alias edges have no cell: label their connection kind in the readable
  route without inventing a cell.
- **Target:** `graph.paths[].endpoint`; in bit mode include `endpoint_bits`.

Use one row per path, including parallel paths to the same target. For multi-cell
routes, retain the intervening signals in the complete readable path so each
cell's position is clear. Forward and backward traces both use the current signal
as source and the reached endpoint as target; do not swap fields based on RTL
port direction. Never prepend a previous checkpoint's route after navigation.

Separate approved expected paths from captured actual paths and identify their
comparison status. For a case without an approved baseline, label the captured
paths as unapproved; do not present them as expected results. If a checkpoint has
not run, label its actual paths `NOT_RUN` rather than copying expected paths. If
an executed checkpoint has no connections, show its current source, `None` for
intermediate cells and `No connections` for target; do not invent a numbered path.

Review the source, every intermediate cell and target against the RTL, raw
netlist and applicable synthesized gate evidence before approval. Apply the same
test-plan presentation to structural and gate suites, transitions and recovery
cases. If the report generator cannot display these fields, report that harness
limitation; do not claim that updating this document changed generated HTML.

## Gate command semantics

The connection-path list and traversed-cell list have separate numbering.
Bare N selects a connection endpoint; gates N and structural N use the current
traversed-cell list. That list is sorted and accumulated across navigation, so
verify the numbered cell ID at the preceding checkpoint. Expansion can change
numbers: inspect the new list before another cell command. cells redisplays the
list; structural all collapses all expanded cells. gates N is not a trace-mode
command and does not replace signal/bits or direction commands.

Gate synthesis uses configured tools.yosys / --yosys-executable even when the
structural netlist already exists and arguments.yosys is false. Allow a timeout
above its 120-second synthesis limit plus traversal time (e.g. 180 seconds, more
for larger designs). Inspect synthesized cell types and surrounding pin mappings;
source RTL plus structural netlist alone is insufficient evidence for every
internal gate route. Capture gate evidence during the walk: synthesis temporary
files are removed by the application. Yosys versions can change gate networks;
report version/environment changes and review fresh candidates before approval.

## Existing cases and migration

Inspect assigned folders before running or changing their cases. Ask once for
update / rewrite / skip when no earlier instruction specifies the choice. Wait
for that choice for dependent work; continue independent new-folder work.

- Update: preserve IDs and coverage, map old checkpoints to new focused cases and
  use free IDs for added cases. Mark uncategorized mixed cases as legacy until
  their coverage has been migrated; never claim they are organized suite coverage.
- Rewrite: restart IDs at C001, preserving valid scenario coverage through an
  old-case/checkpoint → new-suite/case/checkpoint mapping.
- Skip: do not change cases, baselines or artifacts in that folder; report SKIPPED.

Splitting command lists mechanically is unsafe: old checkpoints depended on
previous session state. Rebuild initial arguments and navigation for every new
case. Never copy an old expected graph as proof of a new independent session.
Legacy cases without suite remain executable and run last with --ordered-suites.

## Execution workflow

1. Validate inputs and read README.md, case_catalog.py, suite_policy.py and
   run_graph_tests.py. Confirm folder-scoped selection/artifact isolation.
2. Inventory design and write the coverage matrix plus migration mapping.
3. Generate a missing structural netlist once (arguments.yosys: true), then reuse
   it (false). Gate expansion performs its own selected-cell synthesis.
4. Walk each proposed independent session manually with main.py --config CASE.
   Verify both connection and cell numbers and document expected behavior.
5. Write focused cases with unique expected files; validate actual bits, endpoints,
   coverage references, suite settings, nonempty commands and final q.
6. Record one case at a time; do not bulk-record or bulk-approve:

```bash
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --test-id C001 --record
```

7. Review every candidate checkpoint against independent RTL/netlist/gate evidence.
   Check readable paths, trace graph, numbered cell_views and state assertions.
   Matching candidate and actual is not a correctness check.
8. Approve the unchanged, fully reviewed candidate, then run normal comparison:

```bash
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --test-id C001 --approve
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --test-id C001
```

9. Compare an approved suite, or all suites in order:

```bash
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --all --suite structural_signal_forward
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --all --ordered-suites
./venv/bin/python testing_env/schematic/scripts/generate_test_plan.py --test-folder TC001 --all
```

Ordered suites determine execution order; failures do not prevent independent
later cases from running. Report each suite's unresolved failures before calling
its coverage complete. PASS requires normal comparison exit 0, fresh PASS in
result.json, all checkpoints completed and an empty mismatch.diff.

## Snapshot and baseline contract

Trace graphs remain format 2, scope trace: only current paths, referenced nodes,
cells, edges and selected bit pairs. No historical branches or cached_bit_pairs.
A no-path trace keeps the current node only. Each prompt is projected independently;
selecting B after A-to-B starts a new trace at B. Capture A-to-B while A is current.
trace_endpoint retains all current parallel paths to the exact target and fails
if no such path exists. Validate numbered navigation and readable-path agreement.

Checkpoint envelopes contain step, paths, graph and cell_views. cell_views is
separate session metadata: numbered original structural cells, their types and
structural/gate status. It includes previously traversed cells and expanded originals
even when absent from current paths; never merge those into trace graph geometry.

Categorized baselines and candidates must contain cell_views. Legacy structural
baselines can still compare specified fields without that metadata. Once a case
is categorized or changed, record, review and approve afresh. Never silently
convert snapshots or hand-edit approved expected files. Approval checks identity,
case hash, format, checkpoint completeness, path consistency and state assertions.

## Mismatches and final report

Identify folder, suite, case, checkpoint, coverage ID, reproducing commands,
expected/actual paths, graph and cell views, source evidence, cause and next action.
Distinguish case/baseline, gate synthesis, traversal/mapping, history/cache, harness
and environment failures; label unproven causes as hypotheses. Checkpoints after
failure are NOT_RUN. Never approve mismatches, remove coverage or weaken baselines.

Report coverage by suite and primary pin, including N/A reasons and legacy/unmapped
coverage. Link each case's candidates, expected files, results, console and HTML
report, with record/approve/compare commands and review evidence. Name skipped,
blocked and unverified cases explicitly. Coverage IDs are references, not proof of
completeness; reconcile the matrix independently.

Each checkpoint's test-plan entry must also include the numbered source → ordered
intermediate cells → target breakdown and complete readable paths specified above,
with approved expected and captured actual paths distinguished.

## Boundaries during orchestrated case execution

Edit only assigned cases and generated artifacts/netlists. Expected files are
written only through --approve. Do not change RTL, application code, harness scripts
or this prompt during a test run; report bugs with evidence. A separate explicit
request to maintain the test environment may update harness and guidance.
