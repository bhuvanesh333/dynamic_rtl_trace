# Sequential graph tests

Each case contains one independent CLI session. New cases cover one starting pin,
one trace mode and one direction in a named suite. Cell view (structural or gate)
is separate from signal/bit mode. Dedicated transition cases cover setting changes.
State carries across checkpoints; only the trace after the final command of a
step is compared. Put all CLI arguments at case level and end the session with q.

## Ordered view/mode suites

The runner supports these suites in order:

1. structural_signal_forward
2. structural_signal_backward
3. structural_bit_forward
4. structural_bit_backward
5. gate_signal_forward
6. gate_signal_backward
7. gate_bit_forward
8. gate_bit_backward
9. transitions
10. recovery

Keep cases flat under cases/<workspace folder>/; suite is metadata, not a folder
or part of the case ID. Cover all applicable primary pins within a suite before
moving to the next suite. Build a pin × suite × behavior coverage matrix and map
requirements to checkpoints; use N/A with evidence rather than a checkpoint quota.
Legacy cases without suite remain supported and run last in ordered execution.

```bash
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --all --suite gate_bit_forward
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --all --ordered-suites
./venv/bin/python testing_env/schematic/scripts/generate_test_plan.py --test-folder TC001 --all --suite gate_bit_forward
```

Suite runs continue after independent case failures. --ordered-suites sorts
execution; it does not certify that every required suite or pin has coverage.
Record/review/approve individual cases before suite comparisons.

Each checkpoint must add a distinct observable check. An initial `cells` display
also supplies the cell list needed before navigation; repeating it immediately
without changing state adds no coverage. Keep repeated commands when they test
explicit idempotence, error recovery or a revisit. Retired checkpoint IDs may leave
gaps: after duplicate CP02 is merged into CP01, CP03 retains its identity and
expected filename. The runner's numeric `step` records execution order separately.

Add optional metadata to a complete case (required for newly authored cases):

```json
{
  "suite": "gate_bit_forward",
  "coverage_ids": ["GATE-BIT-FWD-a"],
  "expected_state": {"mode": "bit", "direction": "forward"}
}
```

Steps can also declare coverage_ids, expected_state (signal, mode, bits, direction),
and expected_cell_views mapping exact instance-qualified structural cell IDs to
"gate" or "structural". Case-level assertions apply at every checkpoint;
step-level assertions add requirements, without overriding case assertions.
Suite mode/direction is enforced at every prompt, including intermediate commands.
Structural suites reject active gate views. Gate suites allow structural startup,
but require expansion during the first step and an expanded cell at each checkpoint.
Start bit suites with a real bit_range in arguments. bits all remains bit mode.

## Gate cell view coverage

Bare N selects a connection path. gates N / structural N select from the separate
numbered traversed-cell list. cells redisplays that accumulated list; structural
all collapses all expanded cells. Verify IDs before issuing cell commands because
numbers can change after expansion/navigation. Gate view is per cell, so structural
and expanded cells can coexist in a gate-suite session.

Gate suites keep mode and direction fixed while inspecting expanded topology and
lane mappings. transitions covers expand/collapse/re-expand, multiple independent
cells, parent/child replacement, and surviving-history/root fallback when a current
selection disappears. recovery covers bad cell numbers, unsupported/inout cells,
root-containing expansion and synthesis failures, checking state and console
messages. Environmental failures need isolated fixtures.

Expansion needs configured tools.yosys / --yosys-executable even with yosys:false.
Use timeout_seconds above the 120-second synthesis timeout plus traversal time
(e.g. 180, longer for large designs). Review synthesized gate types and interface
mapping as well as RTL/raw-netlist evidence. Capture synthesis evidence during the
manual walk: application temporary synthesis files are removed. Tool-version
changes may require newly reviewed baselines.

## Trace-only snapshots (format 2)

The application prints paths only. The test-only `scripts/capture_cli.py` launcher
observes the normal path display and serializes its current trace; no graph
serialization or graph display option lives in `rtl_netlist`.

The test runner projects the captured trace onto its current `paths`. It stores only
the starting signal, reached endpoints, intermediate signals and crossed cells
on those paths. The application's full accumulated graph and caches continue to
exist internally, but previous navigation branches are excluded from candidate,
actual and approved expected snapshots.

Each snapshot has `format_version: 2`, `scope: "trace"`, `current`, `nodes`,
`cells`, `edges` and `paths`. Nodes retain hidden/constant metadata. Cells contain
their ID and type. Edges are deduplicated across active paths; paths preserve
their own traversal order, branch numbers and selected bit pairs. No
`cached_bit_pairs` are saved. A no-path trace keeps only the current node and
empty cells/edges/paths. Cached revisits produce complete current traces even
when the traversal creates no new objects.

All current paths are included by default. A step can specify an exact target:

```json
{
  "checkpoint": "CP01_TO_OPERAND",
  "inputs": ["signal"],
  "trace_endpoint": "alu_top.operand_a_q",
  "description": "Check only current paths from req_a_i to operand_a_q.",
  "expected_file": "expected/C001_CP01_to_operand.json"
}
```

All parallel paths to that endpoint are retained. An unmatched target fails the
checkpoint. To capture A-to-B, checkpoint while A is current; selecting B changes
the displayed trace to B's next connections. Earlier navigation segments are
not joined into the snapshot. The runner validates each numbered connection
selection: the next trace must start at the selected endpoint with its mapped
bits and direction. Every prompt is projected independently before checkpoint
capture, so CP02 cannot inherit CP01's path prefix.

Candidate envelopes declare `snapshot_format_version: 2`. Legacy full-graph
candidates and baselines are rejected: use `--record`, review the new trace
against RTL/raw-netlist evidence, then `--approve` and normal comparison.
Approval checks the format and complete checkpoint coverage before writing any
expected files. Do not silently trim old expected graphs during comparison.
Descriptions should assert observable trace behavior, not accumulated cache
contents. Use separate API tests for internal cache invariants.

## Case format

```json
{
  "test_id": "C001",
  "suite": "structural_signal_forward",
  "coverage_ids": ["SIGNAL-FWD-a"],
  "arguments": {
    "yosys": true,
    "rtl_workspace": "Design/test_designs/bitwise/bitwise_and/rtl",
    "yosys_output": "Design/test_designs/bitwise/bitwise_and/yosys_file",
    "module": "bitwise_and",
    "signal_name": "a",
    "bit_range": "None",
    "direction": "forward"
  },
  "timeout_seconds": 120,
  "steps": [
    {
      "checkpoint": "CP01",
      "inputs": ["signal", "1", "1", "b"],
      "description": "Trace forward and return to the previous signal.",
      "expected_file": "expected/C001_signal.json"
    },
    {
      "checkpoint": "CP02",
      "inputs": ["cells", "q"],
      "description": "Inspect traversed structural cells and exit.",
      "expected_file": "expected/C001_cells.json"
    }
  ]
}
```

Save cases as `testing_env/schematic/cases/WORKSPACE_GROUP/ID_PIN_SCENARIO.json`.
For regular cases, use `fwd` or `bwd` followed by `sig` or `bit`. Append `_gate`
for gate cases. For transitions and recovery, name the behavior directly, such as
`view_switch`, `mode_switch`, `invalid_cmd`, or `missing_yosys`.
Each folder contains cases for exactly one RTL workspace and one Yosys output
directory. Multiple files in that folder can use different modules, signals,
bit ranges and directions:

```text
cases/TC001/                   # ALU workspace
    C001_req_a_i_fwd_sig.json
    C002_req_b_i_fwd_bit_gate.json
    C003_a_i_mode_switch.json
    expected/
        C001_CP01_forward.json
        C002_CP01_forward.json
        C003_CP01_forward.json
```

These sibling names illustrate the layout; create scenarios supported by your
design. The filename prefix must match the JSON `test_id`. Result and report folders
use the full filename stem. `--test-id` accepts the short ID or full filename stem.
Case IDs use `C` followed by at least three digits and are unique within their folder. Each folder starts independently at `C001`; use `--test-folder` with `--test-id` to select a case. An ID shared by folders is rejected when the folder is omitted.
Folder names, such as `TC001`, identify the RTL workspace group. All sibling cases share `arguments.rtl_workspace` and
`arguments.yosys_output`; a different workspace belongs in another folder.
Step arguments must not override those paths. Expected files stay inside the
group's `expected/` directory and must be distinct across sibling cases.

Each `steps[].inputs` must be a nonempty list of single-line commands. The final
command of each session must be `q`. A step ending in `q` compares the last graph before
quitting and checks the exit code. End the case there; start another case file
for another session. Other steps compare the graph produced after
their last command, before the next step starts.

Each step has its own `expected_file`, defaulting to `expected/TEST_ID_stepN.json`. Paths must be distinct. Case-level `test_type` (for example `sanity`, `corner`, or `regression`) is displayed in the case report, all-test index, and main usage table. Optional `checkpoint` and `description` document each group. `wait_for` can be set at case or step level (default `q quit: `); the runner requires graph output at each prompt. Each prompt and final process exit has a separate timeout.

## Commands

Run from the project root:

```powershell
# Capture step-final graphs as a candidate for review
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --test-id C001 --record
# After independently reviewing results/TC001/C001/candidate_expected.json, approve it
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --test-id C001 --approve
# Compare the entire workflow against its approved step expectations
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --test-id C001
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --all
# Regenerate reports
.\venv\Scripts\python.exe testing_env/schematic/scripts/generate_test_plan.py --all
```

Recording is not a correctness check. Approval copies the reviewed step graphs without rerunning the application, and rejects a candidate if the case changed. Normal runs never overwrite approved expectations.

`results/WORKSPACE_GROUP/TEST_ID/actual.json` and `expected.json` contain lists of `{step, paths, graph}` snapshots, one per completed step. `paths` contains the readable numbered CLI route strings; `graph` contains the structured trace snapshot. Empty traces have `paths: []`. `candidate_expected.json` contains the same entries under `graphs`, plus the case hash. Displayed paths are checked against the graph at every CLI prompt, and approval rejects inconsistent path/graph candidates. Each newly approved file stores `{step, paths, graph, cell_views}`. The separate `cell_views` list captures numbered original structural cell IDs/types and their structural/gate status, including accumulated cells outside the current trace. Categorized candidates/baselines require this field. Legacy baselines remain usable until migration; changing a case requires fresh recording, review and approval. Comparison checks both the readable paths and structured graph. Older graph-only expected files must be re-recorded, reviewed and approved. `result.json` contains the overall status, per-step `checkpoints`, and input execution entries. The full conversation is retained in `console.log`; `mismatch.diff` contains comparison differences on failure. Expected objects can omit fields; arrays match in length and order. A failed step stops the workflow.

Reports show each step's commands, comparison status and complete readable paths from the latest `actual.json`, including the current signal, mode, bits and direction. Every captured path is displayed without truncation. Checkpoints with no reachable paths are distinguished from checkpoints without a capture. Paths remain separate per checkpoint rather than joining navigation into a single route; stale captures retain the report's STALE status. Open `reports/ALL_TEST_REPORTS.html` or a case's `reports/WORKSPACE_GROUP/CASE_ID/TEST_PLAN.html` directly in your browser.

Select a sibling case by its own ID, for example `--test-folder TC001 --test-id C002` discovers
`cases/TC001/C002.json`. Recording, approval and comparison work the same way
for every sibling. Results and reports remain separate under `results/TC001/C002/`
and `reports/TC001/C002/`. Cases in TC002 use `results/TC002/<case>/` and
`reports/TC002/<case>/`, so repeated local IDs cannot overwrite another folder. Reports show
checkpoint inputs, descriptions and results without editable fields or Save controls.

To navigate manually using only a case's arguments:

```powershell
.\venv\Scripts\python.exe main.py --config testing_env/schematic/cases/TC001/C001_clk_fwd_sig.json
```

`main.py --config` does not execute saved inputs; use the runner for automated conversations.

Interactive direction changes are commands inside `steps[].inputs`, for example
`["backward", "2"]` or `["forward", "1"]`. They use the same process and accumulated
graph. Current mode and bits are preserved. `b` means navigation back and keeps
the active direction. Each case uses one session. New fixed suites retain direction and mode; put deliberate changes in transitions or recovery cases.


## Migrating existing cases

Existing mixed-mode cases are legacy until their coverage is mapped into focused
suites. Preserve valid coverage through an old-case/checkpoint → new-suite/case/
checkpoint mapping. Rebuild each independent session's arguments and navigation;
command lists cannot simply be cut apart. Never reuse prior candidates as evidence
for the new session. Select update/rewrite/skip before modifying existing cases.

Before orchestrated runs, existing folders require the user to choose **update existing cases**, **rewrite all cases**, or **skip this folder**. New or rewritten sets start at `C001` in each folder. Candidates and results store both `test_folder` and `test_id`; approval checks candidate identity and case hash before writing baselines.

Harness identity regression checks:

```bash
./venv/bin/python testing_env/schematic/scripts/test_folder_identity.py
```

## Harness regression checks

```bash
./venv/bin/python -m unittest discover -s testing_env/schematic/scripts -p 'test_*.py' -v
```

Tests use temporary cases/artifacts and never approve repository baselines.
