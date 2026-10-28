# Graph test runner

## Interactive tracing using a test case

Run from the project root with the virtual environment activated:

```powershell
python main.py --config testing_env/cases/TC001/TC001.json --view paths
```

`main.py` reads only the case's `arguments` section. It does not execute saved
`steps`, compare expected graphs, or generate test reports. Enter navigation
commands interactively. Use `paths` (plural) for the numbered connection view.
CLI options override values from the case JSON.

Without activating the environment:

```powershell
.\venv\Scripts\python.exe main.py --config testing_env/cases/TC001/TC001.json --view paths
```

Use `bits all` to trace all bits of the current signal, `signal` to return to
signal mode, a connection number to follow a branch, `b` to go back, and `q` to quit.

The standalone runner launches main.py in graph view, sends saved runtime inputs, and checks nodes, hidden flags, cells, edges and bit mappings against expected JSON. No pytest is required.

## Complete PowerShell commands

First open the project folder:

```powershell
cd "C:\Bhuvanesh\formal_tool\dynamic_rtl_trace"
```

Use the project Python environment for every command below.

### Record a candidate baseline

```powershell
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --test-id TC001 --record
```

Review `testing_env/results/TC001/candidate_expected.json`. Correct the candidate if necessary before approval. Do not record again after editing it, because a new recording overwrites it.

### Approve the reviewed candidate

```powershell
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --test-id TC001 --approve
```

### Run one test

```powershell
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --test-id TC001
```

### Run all tests as a regression

```powershell
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --all
```

### Regenerate one HTML report without running a test

```powershell
.\venv\Scripts\python.exe testing_env/scripts/generate_test_plan.py --test-id TC001
```

### Regenerate all HTML reports without running tests

```powershell
.\venv\Scripts\python.exe testing_env/scripts/generate_test_plan.py --all
```

This also creates `testing_env/reports/ALL_TEST_REPORTS.html`, listing every generated test report with its latest status. Click a test ID to open its checkpoint table.

```powershell
Start-Process "C:\Bhuvanesh\formal_tool\dynamic_rtl_trace\testing_env\reports\ALL_TEST_REPORTS.html"
```

### View the static report (saving requires the server below)

```powershell
Start-Process "C:\Bhuvanesh\formal_tool\dynamic_rtl_trace\testing_env\reports\TC001\TEST_PLAN.html"
```

### Show command help

```powershell
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --help
.\venv\Scripts\python.exe testing_env/scripts/generate_test_plan.py --help
```

If your project environment is already activated, you can use `python` instead of `.\venv\Scripts\python.exe`.

## Automatic HTML reports

The Comments column saves into the project, not browser storage. Start the local report server and keep its terminal running:

```powershell
.\venv\Scripts\python.exe testing_env/scripts/serve_reports.py
```

Open this address in your browser:

```text
http://127.0.0.1:8765/reports/ALL_TEST_REPORTS.html
```

Edit a comment and click Save. Comments are stored in `testing_env/cases/TC001/comments.json` (summary and checkpoint comments are separate entries). They survive report regeneration and work across browsers. Do not edit generated HTML to change saved comments. Direct file:// HTML reports remain viewable, but saving requires the local report server. Stop it with Ctrl+C. Use `--port 8766` if the default port is occupied.

Each completed execution or recording generates `testing_env/reports/TC001/TEST_PLAN.html`. The report contains the test ID, the RTL workspace path from `arguments.rtl_workspace`, and a table with Test, Checkpoint, What is checked, Status and Comments. Approval copies baselines; it does not execute the test or mark recorded graphs as PASS. Run the test after approval for verified checkpoint statuses.

No Markdown test-plan file is needed. Edit checkpoint descriptions and comments in the case JSON. Feature tags are not used by the scripts or reports. The report reads statuses from the latest `result.json`. Reload the HTML after a run.

| Status | Meaning |
| --- | --- |
| PASS | Checkpoint matched the expected graph |
| FAIL | Execution or comparison failed at that checkpoint |
| RECORDED | Graph captured for review; correctness not yet checked |
| NOT RUN | No result available for the checkpoint |
| STALE | Case JSON changed after the latest result |

## 1. Write inputs

Edit `cases/TC001/TC001.json`. Each filename must match its test_id. Set arguments just as you would for main.py. Relative paths start at the project root. The runner enables graph view automatically. Yosys true generates a netlist; false reuses one. The sample uses the executable already configured by main.py.

Each step waits for a prompt, checks or records the graph at that prompt, and then sends input followed by Enter. The sample records the initial graph, sends `bits 2`, records bit mode, sends `signal`, records signal mode and quits.

```json
"steps": [
  {"input": "bits 2"},
  {"input": "signal"},
  {"input": "q"}
]
```

For a module-selection prompt, use a step with `wait_for` set to that prompt, `check_graph` set to false, and `input` set to the module number.

## 2. Record

Run from the project root with your project Python environment:

```powershell
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --test-id TC001 --record
```

Review `results/TC001/candidate_expected.json`. Recording captures actual output; it does not prove correctness. Review the expected connectivity independently. An unsuccessful recording does not produce an approvable candidate.

## 3. Approve

After reviewing the candidate:

```powershell
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --test-id TC001 --approve
```

This creates `cases/TC001/expected/TC001_step1.json`, `TC001_step2.json`, etc. It overwrites existing expected files without rerunning main.py. Approval rejects candidates if their input case changed since recording.

## 4. Test

```powershell
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --test-id TC001
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --all
```

Copy cases/TC001/ to cases/TC002/, rename the input to TC002.json, and change test_id to TC002 to add a test. Remove copied baselines before recording new expectations. Record, review and approve its expected graphs before normal test runs.

## JSON outputs

| File under results/TC001 | Meaning |
| --- | --- |
| actual.json | Actual graphs and step numbers |
| expected.json | Loaded expected graphs and step numbers |
| result.json | Status, command, exit code and failure details |
| mismatch.diff | JSON comparison diff on failure |
| console.log | Process output for debugging |
| candidate_expected.json | Successful recording for review |

Expected objects can omit fields. Lists must match exactly in order and length. Accumulated graph nodes/edges are separate from current-selection paths and bit mappings. A failed comparison reports the mismatched JSON field and saves its actual graph. Normal runs never replace expected baselines.

Optional step fields: `wait_for` (default `q quit: `), `expected_file` (default `expected/TEST_ID_stepN.json`), and `check_graph` (default true). `timeout_seconds` limits each prompt wait and final exit wait.

Application code, graph rendering, and RTL are not modified by this setup.

## Case folder layout

```text
cases/
  TC001/
    TC001.json
    expected/
      TC001_step1.json
      TC001_step2.json
      TC001_step3.json
```

Only cases/TEST_ID/TEST_ID.json files are discovered. Expected JSON files are not treated as test cases.
## Folder organization

```text
testing_env/
  scripts/           # Runner, report generator, and comment server
  cases/TC001/       # Case JSON, expected graphs, and saved comments
  results/TC001/     # Actual graphs, candidate baselines, logs, and status
  reports/
    ALL_TEST_REPORTS.html
    TC001/TEST_PLAN.html
  README.md
```

Run commands from the project root. Generated reports live in `reports/`;
case definitions, approved expectations, and comments stay in `cases/`.

Click the RTL workspace path in a test plan served by `serve_reports.py` to open
its directory in Windows Explorer. Restart the server after script updates.
The folder is resolved from the case JSON relative to the project root.

The final step must send `q` to exit the interactive process cleanly. For an
initial-state-only test, use one step with `"input": "q"`: the runner checks the
initial graph before sending quit. Ending with `signal` leaves the application
waiting for input and causes an EOF error when the runner closes stdin.

## Level 1: simple RTL regression

Build and test the Level 1 collection from the project root:

```powershell
python testing_env/scripts/run_level1_tests.py
```

This creates simple designs in `Design/test_designs/level1/<category>/<design>/rtl/`,
with separate sibling `yosys_file/` outputs, and cases TC101 onward. TC001 and
other existing cases are preserved. RTL is regenerated from the suite's small,
readable specifications on each run; edit the specifications to keep changes.

The suite covers bitwise and reductions, arithmetic, comparisons, logical
operators, shifts, ternary and if/else muxes, case selection, wiring, registers,
synchronous/asynchronous reset, enable, latch, counter, and one child module.
Most data ports are 4 bits wide. Reduction and comparison outputs are 1 bit.

Every case records four CLI checkpoints: initial signal mode, all bits, bit 0,
and return to signal mode before quit. A separate rule verifier follows all
branches and checks every output bit, input dependencies, forward reachability,
and single-bit/all-bit consistency. It approves graph baselines only after
those structural checks pass, then runs the normal graph comparison.
Exact lane rules apply to supported lane-mapped designs. Other cells retain
the tracer's documented conservative bit-dependency policy. These checks do
not establish functional simulation, timing behavior, or formal equivalence.

Build only (no Yosys or trace execution):

```powershell
python testing_env/scripts/run_level1_tests.py --build-only
```

Rebuild and independently verify one case:

```powershell
python testing_env/scripts/run_level1_tests.py --test-id TC101
```

For a normal comparison against approved expectations without regenerating
baselines, use the existing runner:

```powershell
python testing_env/scripts/run_graph_tests.py --test-id TC101
```

Open `reports/LEVEL1_TEST_PLAN.html` for the coverage matrix and latest suite
statuses; `results/level1_summary.json` contains the machine-readable results.
Each linked per-case report includes its RTL directory and four checkpoints.
Start `python testing_env/scripts/serve_reports.py`, then open
`http://127.0.0.1:8765/reports/LEVEL1_TEST_PLAN.html`.

## Every-signal independent schematic checks

```powershell
python testing_env/scripts/verify_level1_schematic.py
python testing_env/scripts/test_schematic_reference.py
```

The verifier reads raw Yosys netlist signal wires, cell pins, hierarchy ports,
and constants. It does not import the production connectivity implementation
or obtain expected connections from actual trace output. For every named
signal, including hidden signals and child-module signals, it checks forward
and backward signal mode and every nonempty bit subset for widths up to 8.
For wider signals it checks every contiguous range (including single bits and
all bits), rather than claiming exhaustive arbitrary subsets.

It compares direct edges and bit mappings, then independently follows hidden
connections to compare full next-visible endpoint reachability, constants,
and cycle termination. All Level 1 signals are small enough for exhaustive
subset coverage. The current collection has 272 named signals and 6,112
signal/bit/direction scenarios.

Expected results are written to `results/TCxxx/schematic_expected.json`;
failures go to `schematic_mismatches.json`. The summary is
`results/level1_schematic_summary.json`. Per-case HTML reports show these checks
and link to the independent expectations. They are separate from the four CLI
checkpoint graphs in each candidate file.

After checks pass, the verifier audits candidate edges, cached bit pairs,
path continuity, path bit mappings, and endpoint completeness. It adds
`independent_verification` provenance to `candidate_expected.json` and updates
approved expectations. Correct graph values are retained; mismatches are not
silently replaced with actual tracer output. Stale candidates are rejected.
The normal Level 1 suite now performs this verification before approval.

This reference models structural schematic dependencies. Supported lane cells
have exact mappings; arithmetic and other unsupported cells explicitly use
conservative all-input dependencies. A PASS under that policy does not imply
exact Boolean influence or RTL simulation equivalence. Existing RTL-level
lane and forward-reachability checks remain part of the Level 1 suite.

## Additional multi-scenario RTL cases

| Test | Scenario | What is checked |
| --- | --- | --- |
| TC142 | Nested if | Two selector levels and all data/control dependencies |
| TC143 | Priority if/else | Priority selection connectivity |
| TC144 | Mixed condition | Comparator and logical enable feeding a mux |
| TC145 | Reconvergent fanout | Shared input splitting into AND/XOR and reconverging through OR |
| TC146 | Bit reversal | Exact reversed RTL bit indices |
| TC147 | Signed extension | Sign-bit replication into high output bits |
| TC148 | Variable slice | Dynamic part-select data and selector connections |
| TC149 | Reset plus enable | Reset/enable/data/clock connectivity and feedback termination |
| TC150 | Two-stage pipeline | Follow the intermediate register in both directions |
| TC151 | Multiple instances | Separate instance identities and shared input fanout |

These extend the original TC101–TC141 collection. They use the same independent
schematic audits, all-signal/all-subset checks, RTL lane rules where supported,
and recorded-then-verified graph comparison. Conditions and sequential tests
are structural dependency checks, not waveform simulation of branch priority
or reset timing.

```powershell
python testing_env/scripts/run_level1_tests.py --test-id TC142
python testing_env/scripts/verify_level1_schematic.py --test-id TC142
```

Use `run_level1_tests.py` without `--test-id` to rebuild and verify all scenarios.

## Interactive multi-hop journeys

```powershell
python testing_env/scripts/run_multihop_tests.py
python testing_env/scripts/run_multihop_tests.py --test-id TC203
```

These tests execute real numbered CLI selections between visible RTL signals.
The chain is `stage1 = a & b; stage2 = stage1 | b; y = ~stage2`.

| Case | Mode | Route |
| --- | --- | --- |
| TC201 | Signal, forward | a -> stage1 -> stage2 -> y |
| TC202 | Signal, backward | y -> stage2 -> stage1 -> a |
| TC203 | Bit 2, forward | a[2] -> stage1[2] -> stage2[2] -> y[2] |
| TC204 | Bit 1, backward | y[1] -> stage2[1] -> stage1[1] -> a[1] |
| TC205 | Bits 3:1, forward | Three hops carrying the selected range |
| TC206 | All bits, backward | Three hops carrying all four bits |

Each case checks the terminal branch, `b` preserving the previous hop's bit
selection, `r` restoring the original signal-mode root, `bits all` after the
journey, and `signal` before quitting. Backward tests verify alternative b
endpoints before selecting the a branch. Accumulated nodes, edges, cached
mappings, complete endpoints, and path continuity are independently checked
against raw schematic connections at each checkpoint, before baseline approval.

Use `python testing_env/scripts/run_graph_tests.py --test-id TC203` for a
comparison-only rerun. Open `reports/MULTIHOP_TEST_PLAN.html` for routes and
statuses. Each linked case report shows the individual hop checkpoints.
The summary is `results/multihop_summary.json`.

## Navigation for every Level 1 RTL (TC101 through TC151)

```powershell
python testing_env/scripts/run_level1_navigation.py
python testing_env/scripts/run_level1_navigation.py --test-id TC145
```

Each base RTL now has two companion test cases, for example
`TC101_NAV_FWD` and `TC101_NAV_BWD`. Both execute actual numbered CLI selections
in signal, single-bit, contiguous-range and all-bit modes. Each journey follows
the RTL's actual visible signals to the target input/output, then checks the
terminal branch (or feedback boundary), back navigation with preserved bits,
root reset, repeated all-bit refinement, and return to signal mode.
One-bit roots exercise the legal range 0:0. A forward single-bit trace chooses
an input bit that actually reaches the output, so unused slice bits are not
incorrectly treated as connected.

A single-operator design has one visible hop. Pipeline, reconvergent and
hierarchy examples have additional hops. The tests do not invent stage1 or
stage2 signals where the original RTL has none. Every checkpoint's accumulated
nodes, edges, bit caches, routes and endpoints are independently audited before
approval and replay comparison. Original RTL and base-case steps are preserved.

Each original case report links to its forward/backward navigation reports.
The summary is `results/level1_navigation_summary.json`. Open
`reports/LEVEL1_NAVIGATION.html` for the complete coverage matrix.
For comparison only:

```powershell
python testing_env/scripts/run_graph_tests.py --test-id TC145_NAV_FWD
```

Navigation uses the existing netlists. If an RTL changes, regenerate that
netlist with the normal Level 1 suite before rebuilding its navigation cases.

The normal `run_level1_tests.py` suite now runs both navigation companions
after each base case passes. Use `--skip-navigation` only for the earlier
base-checkpoint workflow. `--build-only` still performs no execution.
