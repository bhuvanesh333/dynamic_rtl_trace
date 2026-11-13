# Sequential graph tests

Each case contains one interactive session with steps and command lists.
Only the current trace after the last command of each step is compared with that
step's expected JSON. State carries across steps. Put all starting arguments at
case level; do not use step-level `arguments`. Create a separate case file for a
different starting signal, direction or bit range. For example, `C001.json` starts
at `a` forward and `C002.json` starts at `y` backward. Each case ends with `q`.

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
  "arguments": {
    "yosys": true,
    "rtl_workspace": "Design/test_designs/bitwise/bitwise_and/rtl",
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
      "inputs": ["bits 1", "q"],
      "description": "Switch to bit 1 and exit.",
      "expected_file": "expected/C001_bit.json"
    }
  ]
}
```

Save cases as `testing_env/schematic/cases/WORKSPACE_GROUP/TEST_ID.json`.
Each folder contains cases for exactly one RTL workspace and one Yosys output
directory. Multiple files in that folder can use different modules, signals,
bit ranges and directions:

```text
cases/TC001/                   # ALU workspace
    C001.json                 # for example: alu_top.req_a_i, whole signal
    C002.json                 # for example: alu_top.req_b_i, bits 7:4
    C003.json                 # for example: alu_top.u_datapath.a_i, bit 0
    expected/
        C001_CP01_forward.json
        C002_CP01_forward.json
        C003_CP01_forward.json
```

These sibling names illustrate the layout; create scenarios supported by your
design. A case filename must match its `test_id`; the folder name need not.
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

`results/WORKSPACE_GROUP/TEST_ID/actual.json` and `expected.json` contain lists of `{step, paths, graph}` snapshots, one per completed step. `paths` contains the readable numbered CLI route strings; `graph` contains the structured trace snapshot. Empty traces have `paths: []`. `candidate_expected.json` contains the same entries under `graphs`, plus the case hash. Displayed paths are checked against the graph at every CLI prompt, and approval rejects inconsistent path/graph candidates. Each approved file under `cases/GROUP/expected/` stores the complete `{step, paths, graph}` checkpoint, matching its candidate entry. Comparison checks both the readable paths and structured graph. Older graph-only expected files must be re-recorded, reviewed and approved. `result.json` contains the overall status, per-step `checkpoints`, and input execution entries. The full conversation is retained in `console.log`; `mismatch.diff` contains comparison differences on failure. Expected objects can omit fields; arrays match in length and order. A failed step stops the workflow.

Reports show each step's commands and comparison status. Open `reports/ALL_TEST_REPORTS.html` or a case's `reports/WORKSPACE_GROUP/CASE_ID/TEST_PLAN.html` directly in your browser.

Select a sibling case by its own ID, for example `--test-folder TC001 --test-id C002` discovers
`cases/TC001/C002.json`. Recording, approval and comparison work the same way
for every sibling. Results and reports remain separate under `results/TC001/C002/`
and `reports/TC001/C002/`. Cases in TC002 use `results/TC002/<case>/` and
`reports/TC002/<case>/`, so repeated local IDs cannot overwrite another folder. Reports show
checkpoint inputs, descriptions and results without editable fields or Save controls.

To navigate manually using only a case's arguments:

```powershell
.\venv\Scripts\python.exe main.py --config testing_env/schematic/cases/TC001/C001.json
```

`main.py --config` does not execute saved inputs; use the runner for automated conversations.

Interactive direction changes are commands inside `steps[].inputs`, for example
`["backward", "2"]` or `["forward", "1"]`. They use the same process and accumulated
graph. Current mode and bits are preserved. `b` means navigation back and keeps
the active direction. Each case uses one session and can include in-session direction changes; use separate case files for fresh sessions.


## Current DFF cases

All four cases are under `cases/TC001/` and share the DFF RTL workspace and
its Yosys output directory. Their IDs and filenames use `C`:

| Case | Root | Coverage |
| --- | --- | --- |
| `C001.json` | `top_module_dff.a` | 28 input, bit-selection, history, direction and recovery checkpoints |
| `C002.json` | `top_module_dff.u_dff.q[2:1]` | 8 register-data/control and hierarchy checkpoints |
| `C003.json` | `top_module_dff.out` | 6 direct-output hierarchy and direction checkpoints |
| `C004.json` | `top_module_dff.a[3]` | 5 fresh bit-3 navigation and direction checkpoints |

For example:

```bash
./venv/bin/python testing_env/schematic/scripts/run_graph_tests.py --test-folder TC001 --test-id C001
./venv/bin/python main.py --config testing_env/schematic/cases/TC001/C001.json
```

Results and reports are stored under `results/TC001/C001/` and `reports/TC001/C001/`;
other cases use their folder and local IDs. Existing `TC`-prefixed case files remain supported
for compatibility. Use `C`-prefixed IDs for new cases.

Before orchestrated runs, existing folders require the user to choose **update existing cases**, **rewrite all cases**, or **skip this folder**. New or rewritten sets start at `C001` in each folder. Candidates and results store both `test_folder` and `test_id`; approval checks candidate identity and case hash before writing baselines.

Harness identity regression checks:

```bash
./venv/bin/python testing_env/schematic/scripts/test_folder_identity.py
```
