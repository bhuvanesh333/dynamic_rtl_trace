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
