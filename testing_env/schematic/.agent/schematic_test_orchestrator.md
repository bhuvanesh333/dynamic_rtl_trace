# Focused schematic test orchestrator

Test only the important signals and the basic tracing behavior needed to understand
one RTL design. Keep the test set small. Do not build coverage for every possible
signal, bit, branch, navigation path, cell view or error scenario.

## Input

Use these workspace mappings in folder order. Paths are relative to the project
root. Process one RTL workspace at a time.

```json
{
  "rtl_workspaces": [
    {
      "test_folder": "TC001",
      "rtl_workspace": "Design/test_designs/ALU/rtl",
      "yosys_output": "Design/test_designs/ALU/yosys_file"
    },
    {
      "test_folder": "TC002",
      "rtl_workspace": "Design/test_designs/arithmetic/arithmetic_example/rtl",
      "yosys_output": "Design/test_designs/arithmetic/arithmetic_example/yosys_file"
    },
    {
      "test_folder": "TC003",
      "rtl_workspace": "Design/test_designs/arithmetic/arithmetic_saturating_add/rtl",
      "yosys_output": "Design/test_designs/arithmetic/arithmetic_saturating_add/yosys_file"
    },
    {
      "test_folder": "TC004",
      "rtl_workspace": "Design/test_designs/bitwise/bitwise_and/rtl",
      "yosys_output": "Design/test_designs/bitwise/bitwise_and/yosys_file"
    },
    {
      "test_folder": "TC005",
      "rtl_workspace": "Design/test_designs/bitwise/bitwise_not/rtl",
      "yosys_output": "Design/test_designs/bitwise/bitwise_not/yosys_file"
    },
    {
      "test_folder": "TC006",
      "rtl_workspace": "Design/test_designs/bus_operations/bus_indexed_slice/rtl",
      "yosys_output": "Design/test_designs/bus_operations/bus_indexed_slice/yosys_file"
    },
    {
      "test_folder": "TC007",
      "rtl_workspace": "Design/test_designs/bus_operations/bus_operations_example/rtl",
      "yosys_output": "Design/test_designs/bus_operations/bus_operations_example/yosys_file"
    },
    {
      "test_folder": "TC008",
      "rtl_workspace": "Design/test_designs/case_statement/case_priority_encoder/rtl",
      "yosys_output": "Design/test_designs/case_statement/case_priority_encoder/yosys_file"
    },
    {
      "test_folder": "TC009",
      "rtl_workspace": "Design/test_designs/case_statement/case_statement_example/rtl",
      "yosys_output": "Design/test_designs/case_statement/case_statement_example/yosys_file"
    },
    {
      "test_folder": "TC010",
      "rtl_workspace": "Design/test_designs/combinational/combinational_decoder/rtl",
      "yosys_output": "Design/test_designs/combinational/combinational_decoder/yosys_file"
    },
    {
      "test_folder": "TC011",
      "rtl_workspace": "Design/test_designs/combinational/combinational_example/rtl",
      "yosys_output": "Design/test_designs/combinational/combinational_example/yosys_file"
    },
    {
      "test_folder": "TC012",
      "rtl_workspace": "Design/test_designs/comparison/comparison_example/rtl",
      "yosys_output": "Design/test_designs/comparison/comparison_example/yosys_file"
    },
    {
      "test_folder": "TC013",
      "rtl_workspace": "Design/test_designs/comparison/comparison_range_check/rtl",
      "yosys_output": "Design/test_designs/comparison/comparison_range_check/yosys_file"
    },
    {
      "test_folder": "TC014",
      "rtl_workspace": "Design/test_designs/concatenation/concatenation_byte_swap/rtl",
      "yosys_output": "Design/test_designs/concatenation/concatenation_byte_swap/yosys_file"
    },
    {
      "test_folder": "TC015",
      "rtl_workspace": "Design/test_designs/concatenation/concatenation_example/rtl",
      "yosys_output": "Design/test_designs/concatenation/concatenation_example/yosys_file"
    },
    {
      "test_folder": "TC016",
      "rtl_workspace": "Design/test_designs/conditional/conditional_example/rtl",
      "yosys_output": "Design/test_designs/conditional/conditional_example/yosys_file"
    },
    {
      "test_folder": "TC017",
      "rtl_workspace": "Design/test_designs/conditional/conditional_priority/rtl",
      "yosys_output": "Design/test_designs/conditional/conditional_priority/yosys_file"
    },
    {
      "test_folder": "TC018",
      "rtl_workspace": "Design/test_designs/continuous_assignment/continuous_assignment_example/rtl",
      "yosys_output": "Design/test_designs/continuous_assignment/continuous_assignment_example/yosys_file"
    },
    {
      "test_folder": "TC019",
      "rtl_workspace": "Design/test_designs/continuous_assignment/continuous_assignment_open_drain/rtl",
      "yosys_output": "Design/test_designs/continuous_assignment/continuous_assignment_open_drain/yosys_file"
    },
    {
      "test_folder": "TC020",
      "rtl_workspace": "Design/test_designs/fsm/fsm_example/rtl",
      "yosys_output": "Design/test_designs/fsm/fsm_example/yosys_file"
    },
    {
      "test_folder": "TC021",
      "rtl_workspace": "Design/test_designs/fsm/fsm_request_ack/rtl",
      "yosys_output": "Design/test_designs/fsm/fsm_request_ack/yosys_file"
    },
    {
      "test_folder": "TC022",
      "rtl_workspace": "Design/test_designs/function_task/function_task_example/rtl",
      "yosys_output": "Design/test_designs/function_task/function_task_example/yosys_file"
    },
    {
      "test_folder": "TC023",
      "rtl_workspace": "Design/test_designs/function_task/function_task_nibble_flags/rtl",
      "yosys_output": "Design/test_designs/function_task/function_task_nibble_flags/yosys_file"
    },
    {
      "test_folder": "TC024",
      "rtl_workspace": "Design/test_designs/hierarchy/hierarchy_example/rtl",
      "yosys_output": "Design/test_designs/hierarchy/hierarchy_example/yosys_file"
    },
    {
      "test_folder": "TC025",
      "rtl_workspace": "Design/test_designs/hierarchy/hierarchy_nested/rtl",
      "yosys_output": "Design/test_designs/hierarchy/hierarchy_nested/yosys_file"
    },
    {
      "test_folder": "TC026",
      "rtl_workspace": "Design/test_designs/logical/logical_alarm/rtl",
      "yosys_output": "Design/test_designs/logical/logical_alarm/yosys_file"
    },
    {
      "test_folder": "TC027",
      "rtl_workspace": "Design/test_designs/logical/logical_example/rtl",
      "yosys_output": "Design/test_designs/logical/logical_example/yosys_file"
    },
    {
      "test_folder": "TC028",
      "rtl_workspace": "Design/test_designs/loops/loops_bit_reverse/rtl",
      "yosys_output": "Design/test_designs/loops/loops_bit_reverse/yosys_file"
    },
    {
      "test_folder": "TC029",
      "rtl_workspace": "Design/test_designs/loops/loops_example/rtl",
      "yosys_output": "Design/test_designs/loops/loops_example/yosys_file"
    },
    {
      "test_folder": "TC030",
      "rtl_workspace": "Design/test_designs/memory/memory_example/rtl",
      "yosys_output": "Design/test_designs/memory/memory_example/yosys_file"
    },
    {
      "test_folder": "TC031",
      "rtl_workspace": "Design/test_designs/memory/memory_sync_rom/rtl",
      "yosys_output": "Design/test_designs/memory/memory_sync_rom/yosys_file"
    },
    {
      "test_folder": "TC032",
      "rtl_workspace": "Design/test_designs/multi_module/multi_module_example/rtl",
      "yosys_output": "Design/test_designs/multi_module/multi_module_example/yosys_file"
    },
    {
      "test_folder": "TC033",
      "rtl_workspace": "Design/test_designs/multi_module/multi_module_parallel/rtl",
      "yosys_output": "Design/test_designs/multi_module/multi_module_parallel/yosys_file"
    },
    {
      "test_folder": "TC034",
      "rtl_workspace": "Design/test_designs/parameter_generate/parameter_generate_example/rtl",
      "yosys_output": "Design/test_designs/parameter_generate/parameter_generate_example/yosys_file"
    },
    {
      "test_folder": "TC035",
      "rtl_workspace": "Design/test_designs/parameter_generate/parameter_generate_lane_pairs/rtl",
      "yosys_output": "Design/test_designs/parameter_generate/parameter_generate_lane_pairs/yosys_file"
    },
    {
      "test_folder": "TC036",
      "rtl_workspace": "Design/test_designs/sequential/DFF/rtl",
      "yosys_output": "Design/test_designs/sequential/DFF/yosys_file"
    },
    {
      "test_folder": "TC037",
      "rtl_workspace": "Design/test_designs/sequential/sequential_counter/rtl",
      "yosys_output": "Design/test_designs/sequential/sequential_counter/yosys_file"
    },
    {
      "test_folder": "TC038",
      "rtl_workspace": "Design/test_designs/shift/shift_arithmetic/rtl",
      "yosys_output": "Design/test_designs/shift/shift_arithmetic/yosys_file"
    },
    {
      "test_folder": "TC039",
      "rtl_workspace": "Design/test_designs/shift/shift_example/rtl",
      "yosys_output": "Design/test_designs/shift/shift_example/yosys_file"
    },
    {
      "test_folder": "TC040",
      "rtl_workspace": "Design/test_designs/signedness/signedness_example/rtl",
      "yosys_output": "Design/test_designs/signedness/signedness_example/yosys_file"
    },
    {
      "test_folder": "TC041",
      "rtl_workspace": "Design/test_designs/signedness/signedness_signed_multiply/rtl",
      "yosys_output": "Design/test_designs/signedness/signedness_signed_multiply/yosys_file"
    }
  ]
}
```

- `test_folder` identifies the case folder under `testing_env/schematic/cases/`.
- `rtl_workspace` contains the RTL sources.
- `yosys_output` contains that workspace's shared structural netlist.
- Validate all fields and source paths before writing cases. Report missing RTL;
  do not guess a replacement path. Create a missing output directory only at its
  supplied path.
- Before using an occupied folder, check its existing workspace/output mapping.
  Never repurpose an occupied folder or duplicate an existing workspace in a new
  folder. Report conflicts and continue independent work.

## Required scope: important signals, forward/backward, mode change

Read the RTL and choose the smallest useful set of important top-level signals,
normally 2–4 signals per design. This is guidance, not a quota: a small design may
need fewer, and an extra control signal needs a concrete RTL-based reason.

Prioritize:

- The main data input or request signal.
- The main result, response or state output.
- A select, enable, handshake, clock or reset only when it is needed to understand
  the selected behavior. Do not automatically include every control pin.

List the selected signals and briefly explain why each matters. Leave the other
signals outside this run's scope; do not create a pin-by-suite coverage matrix for
all ports or label unselected signals as missing coverage.

Create only these cases by default:

| Case | Scope |
| --- | --- |
| `structural_signal_forward` | One forward whole-signal trace for each selected signal |
| `structural_signal_backward` | One backward whole-signal trace for each selected signal |
| `transitions` | One representative mode-change session per workspace |

The normal new-case count is `2 × selected signals + 1`. This is a default plan,
not a requirement to duplicate valid existing cases. Do not add cases beyond this
scope unless a concrete issue prevents checking the selected behavior or the user
explicitly asks for more coverage.

For each forward/backward case:

- Start at the selected important signal in whole-signal mode and the assigned
  direction. Keep that mode and direction fixed throughout the case.
- Verify the displayed connections against RTL and raw netlist evidence, including
  any branches already present in that displayed trace.
- An expected empty trace is valid; explain it from the design.
- When the root trace has connections, select a real displayed connection number
  and capture the next trace at its actual mapped endpoint. A root-only
  `inputs: ["cells", "q"]` case does not verify next traversal and cannot satisfy
  this navigation requirement. Prefer a meaningful data or hierarchy/register
  dependency over a literal endpoint when one is available.
- If that endpoint has another meaningful connection to a different signal,
  follow one more real connection and capture its next trace. Two forward
  selections are sufficient for this focused navigation check; do not walk every
  reachable endpoint or explore the whole hierarchy. Do not invent a connection
  number, force a second hop through a cycle or fabricate a path at a dead end.
- Put each selected connection number in its own checkpoint's `inputs`. Assert
  the actual mapped signal, bits, mode and direction after each selection, rather
  than keeping the original root signal as every checkpoint's expected state.
- Return with `b` once per selected connection, checking the restored selection
  after each return. Then use separate `r`, `cells` and final `q` checkpoints to
  verify the original root, its cached current trace and clean exit. Each
  checkpoint must contain only its current trace, without earlier path prefixes.
- When the root has no connections, a single checkpoint with
  `inputs: ["cells", "q"]` is valid. Explain the empty trace from RTL/raw netlist
  evidence, and state that next traversal is unavailable for this selection.
- Preserve valid existing root-only cases and their baselines. If they lack the
  required next traversal, add a small navigation case under a free case ID and
  link it to the original selected signal/direction. Reused root-only results must
  not be presented as evidence that numeric next traversal was executed.

For the single representative `transitions` case:

1. Start in forward whole-signal mode on one selected signal, preferably a vector.
2. Change `signal -> bit` using one meaningful valid bit or range from the RTL.
3. Change `bit -> signal` and verify the restored whole-signal trace.
4. Change `forward -> backward -> forward` in that same focused session.
5. End once with `q`.

Use the scalar's actual declared index when no selected vector exists. Do not
invent a scalar range. One representative bit/range is sufficient; do not add
boundary-lane, every-bit, every-range or `bits all` combinations by default.

Gate expansion/collapse, standalone bit suites, exhaustive navigation, nested
parent/child replacement, multi-cell combinations, invalid commands, unsupported
cells, missing-tool tests, synthesis failure/timeout fixtures and exhaustive
regression suites are outside this default scope. Run them only when specifically
requested or necessary to reproduce a concrete issue in the focused checks.

The focused scope above takes precedence over broader suite or migration examples
in the README. Do not turn this run back into an all-scenarios test campaign.

## Preserve existing work

Inspect existing cases and artifacts before creating anything.

- Reuse valid cases, approved baselines, netlists and reports. Leave unrelated
  existing work untouched, even if it contains broader scenarios from an earlier
  run. Do not delete it to reduce the visible case count.
- Preserve folder names, case IDs, checkpoint IDs and valid coverage references.
  Do not rename, renumber, rewrite, re-record or re-approve valid work merely
  because a new run has started.
- Create only missing focused cases. Update an existing case only when a specific
  defect or stale input prevents checking the requested behavior, and record the
  reason. Use a free case ID for a genuinely new case.
- Do not ask for update / rewrite / skip; the user's choice is already to preserve
  valid work and make only necessary updates.
- Select only the focused cases for execution. Do not use `--all` or
  `--ordered-suites` if that would run unrelated legacy, gate, recovery or bit
  suites. Prefer an existing focused case. If an old case combines unrelated
  scenarios, leave it untouched and add a small separate case only when needed;
  do not run the broad case just to cover one selected behavior.
- Label reused results `REUSED`. Claim a fresh `PASS` only after a new normal
  comparison completes successfully. Refresh artifacts only for the requested
  validation scope.

## Case identity and metadata

Keep cases flat under `cases/<test_folder>/`, with baselines under `expected/`:

```text
cases/TC002/
    C001_a_fwd_sig.json
    C002_a_bwd_sig.json
    C003_sum_fwd_sig.json
    C004_sum_bwd_sig.json
    C005_a_mode_switch.json
    expected/
        C001_CP01.json
```

Use `(test_folder, test_id)` as identity. The filename ID prefix must match
`test_id`. Start new folders at `C001`; preserve IDs in existing folders. Use
`ID_PIN_fwd_sig.json`, `ID_PIN_bwd_sig.json`, and `ID_PIN_mode_switch.json`.

All sibling cases share the supplied `rtl_workspace` and `yosys_output`.
Put CLI arguments at case level; steps must not override them. Use:

- `suite`: `structural_signal_forward`, `structural_signal_backward` or
  `transitions`, as appropriate.
- `coverage_ids`: focused references for the selected behavior, not references
  implying exhaustive coverage.
- `expected_state`: assert signal mode and assigned direction for regular cases;
  assert the intended mode, direction and actual selected bits at each transition
  checkpoint.
- `expected_file`: a unique baseline path per checkpoint under `expected/`.

Regular cases must remain structural. Preserve the existing snapshot format 2,
trace-only graph and separate `cell_views` contract. Each checkpoint represents
only its current displayed trace; never join an earlier navigation route into it.

## Execution and approval

### Shared-wire aliases

Before recording or approving, compare alias names with `netnames[].bits` in
the raw netlist. Names sharing wire IDs describe the same electrical wire;
`[alias]` is not a cell. Reject any displayed path containing an alias-only
cycle, for example `start -> [alias] -> $procmux$12_CMP -> [alias] -> start`.
Such a route is not hardware feedback and must not become a numbered choice
or an approved expectation. Keep legitimate aliases to distinct named endpoints
and feedback passing through real cells. Check both signal and bit modes.
The harness must enforce this independently of baseline comparison, including
during recording and approval. After removing an invalid route, recheck numeric
navigation commands against the corrected display before reviewing a candidate.

1. Read `README.md`, `scripts/case_catalog.py`, `scripts/suite_policy.py` and
   `scripts/run_graph_tests.py` for harness behavior, using this document's focused
   scope when their examples describe broader testing.
2. Validate workspace mappings, select important signals, and write a short plan:
   signal, reason, forward case, backward case and representative mode-change case.
   No exhaustive coverage inventory or migration campaign is required.
3. Reuse the structural netlist. Generate it once only if missing or demonstrably
   stale; use `arguments.yosys: false` when reusing it.
4. Walk each proposed session with `main.py --config CASE`. Verify real connection
   numbers and the selected signal/bit indices from RTL and raw netlist evidence.
5. Author only missing focused cases or necessary fixes. For each nonempty regular
   trace, verify that the selected case actually sends a connection number and
   captures the resulting endpoint trace; root-only inspection is insufficient.
   Keep commands short and finish each session with one final `q`.
6. For a new or changed case, record one case, independently review its candidate,
   approve that unchanged reviewed candidate, then run a normal comparison:

```bash
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC002 --test-id C001 --record
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC002 --test-id C001 --approve
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC002 --test-id C001
```

Recording alone is not a correctness check. Do not bulk-record or bulk-approve.
Never approve a mismatch, hand-edit an approved baseline, weaken an expectation
or silently convert legacy snapshots. Existing valid cases need only a normal
comparison when a fresh run is requested; do not re-record or re-approve them.

A fresh `PASS` requires comparison success, fresh `PASS` in `result.json`, every
planned checkpoint completed and an empty `mismatch.diff`. Label checkpoints
following a failure `NOT_RUN`.

## Focused report

Report only the selected important signals and the requested behaviors:

- Workspace and selected signals, with their RTL-based reasons.
- Forward/backward results and the representative mode-change result.
- `PASS`, `FAIL`, `REUSED`, `BLOCKED` or `NOT_RUN`, with brief causes where needed.
- Links to the selected cases, baselines, actual captures, console logs and HTML
  reports. Explain any real failure with expected/actual paths and source evidence.

### Required checkpoint table

For each selected case, present one readable Markdown table with exactly these
columns, in this order:

| Checkpoint | Coverage | Inputs | Description | State assertions | Complete readable path | Final comparison |
| --- | --- | --- | --- | --- | --- | --- |

Use one row per planned checkpoint, in execution order. Include every checkpoint
of the selected case, including back, root, revisit and exit checkpoints when
they exist. Apply the next-traversal coverage rules above; the table layout alone
does not establish that traversal was executed. Preserve checkpoint and coverage
IDs; the example below does not change the workspace mappings or case identities.

- **Checkpoint:** the actual checkpoint ID, such as `CP01`.
- **Coverage:** the checkpoint's actual coverage reference, such as
  `TC001-structural_signal_forward-a-regular-01`. Preserve multiple references if
  present. If none is assigned, write `Not specified`; do not invent an ID.
- **Inputs:** the exact command or ordered commands consumed at this checkpoint,
  such as `cells`, `1`, `b`, `r` or `q`. For multiple commands, use a JSON array
  such as `["cells", "q"]`.
- **Description:** a short explanation of the behavior being checked.
- **State assertions:** the checkpoint's JSON assertions, including `current`
  (`signal`, `mode`, `bits`, `direction`) and asserted `cells` views where present.
  Preserve actual signal names, bit indices and cell IDs. Do not invent assertions
  absent from the case. For transition cases, show the intended state at that
  checkpoint. These are expectations; they do not imply comparison success.
- **Complete readable path:** every captured path from `graph.paths[]`, numbered
  from `1.` within the row, in the form
  `source -> [cell ID] -> intermediate signal -> [cell ID] -> target`. Start at
  `graph.current.signal` and its actual bits in both directions. Preserve ordered
  intermediate cells, cell types, bit pairs and parallel paths from the capture;
  add type/bit mapping annotations when present. Do not invent cells for aliases
  or retain a previous checkpoint's navigation prefix. Separate parallel paths
  with `<br>` so each numbered path renders on its own line inside the cell.
- **Final comparison:** the checkpoint result supported by the normal comparison:
  `PASS`, `FAIL`, `REUSED`, `BLOCKED` or `NOT_RUN`. Use the fresh `PASS` requirements
  above; never copy the example's results into an unverified report. Include a
  brief cause or evidence link for a failure or blocked result.

Keep each table row on one physical Markdown line. Use inline code for JSON,
commands, IDs and paths. Escape literal `|` characters in cell content as `\|`.
Use `<br>` for line breaks inside a cell, with no blank spacer tables, empty rows
or HTML-space placeholders between rows.

The readable paths in the table are captured actual paths. Keep approved expected
paths separate; for a mismatch, show the expected and actual paths in a clearly
labelled comparison immediately below the table. For an executed empty trace,
write `source -> No connections`. For an unexecuted checkpoint, write `NOT_RUN`
in the path and result columns; do not present an expected path as observed data.
An exit checkpoint may show the last displayed trace only when its capture retains
that trace; otherwise state `No trace captured` without fabricating a path.
If the standard report lacks these fields, report that limitation and provide
this supplemental table from the case and captured artifacts without changing
the harness.

### Example checkpoint table

This illustrates the requested layout for an existing DFF navigation case. Its
eight checkpoints are illustrative, not a minimum checkpoint count. Generate
real rows from the selected case and its verified results.

| Checkpoint | Coverage | Inputs | Description | State assertions | Complete readable path | Final comparison |
| --- | --- | --- | --- | --- | --- | --- |
| CP01 | TC001-structural_signal_forward-a-regular-01 | `cells` | Whole-signal or selected-lane trace at the original primary pin; inspect structural cells. | `{"current":{"signal":"top_module_dff.a","mode":"signal","bits":[],"direction":"forward"},"cells":{"top_module_dff:cell:u_dff":"structural"}}` | 1. `top_module_dff.a -> [top_module_dff:cell:u_dff] -> top_module_dff.u_dff.a` | PASS |
| CP02 | TC001-structural_signal_forward-a-regular-02 | `1` | Follow original connection 1; new trace starts at its actual mapped endpoint. | `{"current":{"signal":"top_module_dff.u_dff.a","mode":"signal","bits":[],"direction":"forward"},"cells":{"top_module_dff.u_dff:cell:$driver$q":"structural","top_module_dff.u_dff:cell:$procmux$1":"structural","top_module_dff:cell:u_dff":"structural"}}` | 1. `top_module_dff.u_dff.a -> [top_module_dff.u_dff:cell:$procmux$1] -> top_module_dff.u_dff.$procmux$1_Y -> [top_module_dff.u_dff:cell:$driver$q] -> top_module_dff.u_dff.q` | PASS |
| CP03 | TC001-structural_signal_forward-a-regular-03 | `1` | Continue through a real hierarchy/register dependency. | `{"current":{"signal":"top_module_dff.u_dff.q","mode":"signal","bits":[],"direction":"forward"},"cells":{"top_module_dff.u_dff:cell:$driver$q":"structural","top_module_dff.u_dff:cell:$procmux$1":"structural","top_module_dff:cell:u_dff":"structural"}}` | 1. `top_module_dff.u_dff.q -> [top_module_dff:cell:u_dff] -> top_module_dff.out`<br>2. `top_module_dff.u_dff.q -> [top_module_dff.u_dff:cell:$procmux$1] -> top_module_dff.u_dff.$procmux$1_Y -> [top_module_dff.u_dff:cell:$driver$q] -> top_module_dff.u_dff.q` | PASS |
| CP04 | TC001-structural_signal_forward-a-regular-04 | `b` | Return from the hierarchy/register dependency. | `{"current":{"signal":"top_module_dff.u_dff.a","mode":"signal","bits":[],"direction":"forward"},"cells":{"top_module_dff.u_dff:cell:$driver$q":"structural","top_module_dff.u_dff:cell:$procmux$1":"structural","top_module_dff:cell:u_dff":"structural"}}` | 1. `top_module_dff.u_dff.a -> [top_module_dff.u_dff:cell:$procmux$1] -> top_module_dff.u_dff.$procmux$1_Y -> [top_module_dff.u_dff:cell:$driver$q] -> top_module_dff.u_dff.q` | PASS |
| CP05 | TC001-structural_signal_forward-a-regular-05 | `b` | Return to the previous selection, preserving mapped bits and direction. | `{"current":{"signal":"top_module_dff.a","mode":"signal","bits":[],"direction":"forward"},"cells":{"top_module_dff.u_dff:cell:$driver$q":"structural","top_module_dff.u_dff:cell:$procmux$1":"structural","top_module_dff:cell:u_dff":"structural"}}` | 1. `top_module_dff.a -> [top_module_dff:cell:u_dff] -> top_module_dff.u_dff.a` | PASS |
| CP06 | TC001-structural_signal_forward-a-regular-06 | `r` | Return to the original primary pin and its original full-signal or bit selection. | `{"current":{"signal":"top_module_dff.a","mode":"signal","bits":[],"direction":"forward"},"cells":{"top_module_dff.u_dff:cell:$driver$q":"structural","top_module_dff.u_dff:cell:$procmux$1":"structural","top_module_dff:cell:u_dff":"structural"}}` | 1. `top_module_dff.a -> [top_module_dff:cell:u_dff] -> top_module_dff.u_dff.a` | PASS |
| CP07 | TC001-structural_signal_forward-a-regular-07 | `cells` | Revisit the root trace and cached paths without retaining prior path prefixes. | `{"current":{"signal":"top_module_dff.a","mode":"signal","bits":[],"direction":"forward"},"cells":{"top_module_dff.u_dff:cell:$driver$q":"structural","top_module_dff.u_dff:cell:$procmux$1":"structural","top_module_dff:cell:u_dff":"structural"}}` | 1. `top_module_dff.a -> [top_module_dff:cell:u_dff] -> top_module_dff.u_dff.a` | PASS |
| CP08 | TC001-structural_signal_forward-a-regular-08 | `q` | Exit once after the final reviewed trace. | `{"current":{"signal":"top_module_dff.a","mode":"signal","bits":[],"direction":"forward"},"cells":{"top_module_dff.u_dff:cell:$driver$q":"structural","top_module_dff.u_dff:cell:$procmux$1":"structural","top_module_dff:cell:u_dff":"structural"}}` | 1. `top_module_dff.a -> [top_module_dff:cell:u_dff] -> top_module_dff.u_dff.a` | PASS |

Do not claim all-port, all-bit, all-scenario or exhaustive regression coverage.
Signals and scenarios deliberately excluded by this focused scope are not test
failures and do not require additional cases or a design-wide N/A matrix.

## Boundaries

During a test run, edit only the selected cases and their generated artifacts or
necessary netlists. Expected files are written only through `--approve`. Do not
change RTL, application code, harness scripts or this prompt as part of execution.
Report application bugs with evidence. Editing these instructions is separate
maintenance and does not itself authorize running tests.
