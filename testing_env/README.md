# Graph test runner

This folder contains one standalone runner and JSON input cases. No pytest is
required. It launches the existing main.py in graph view, sends runtime inputs,
and checks nodes, hidden flags, cells, edges and bit mappings against JSON.

## 1. Write inputs

Edit `cases/TC001/TC001.json`. Each filename must match its test_id. Set arguments
just as you would for main.py. Relative paths start at the project root.
The runner enables graph view automatically. Yosys true generates a netlist;
false reuses one. The sample uses the executable already configured by main.py.

Each step waits for a prompt, checks or records the graph at that prompt, and
then sends input followed by Enter. The sample records the initial graph,
sends `bits 2`, records bit mode, sends `signal`, records signal mode and quits.

```json
"steps": [
  {"input": "bits 2"},
  {"input": "signal"},
  {"input": "q"}
]
```

For a module-selection prompt, use a step with `wait_for` set to that prompt,
`check_graph` set to false, and `input` set to the module number.

## 2. Record

Run from the project root with your project Python environment:

```powershell
python testing_env/run_graph_tests.py --test-id TC001 --record
```

Review `results/TC001/candidate_expected.json`. Recording captures actual output;
it does not prove correctness. Review the expected connectivity independently.
An unsuccessful recording does not produce an approvable candidate.

## 3. Approve

After reviewing the candidate:

```powershell
python testing_env/run_graph_tests.py --test-id TC001 --approve
```

This creates `cases/TC001/expected/TC001_step1.json`, `TC001_step2.json`, etc. It overwrites
existing expected files without rerunning main.py. Approval rejects candidates
if their input case changed since recording.

## 4. Test

```powershell
python testing_env/run_graph_tests.py --test-id TC001
python testing_env/run_graph_tests.py --all
```

Copy cases/TC001/ to cases/TC002/, rename the input to TC002.json, and change test_id to TC002 to add a test. Remove copied baselines before recording new expectations.
Record, review and approve its expected graphs before normal test runs.

## JSON outputs

| File under results/TC001 | Meaning |
| --- | --- |
| actual.json | Actual graphs and step numbers |
| expected.json | Loaded expected graphs and step numbers |
| result.json | Status, command, exit code and failure details |
| mismatch.diff | JSON comparison diff on failure |
| console.log | Process output for debugging |
| candidate_expected.json | Successful recording for review |

Expected objects can omit fields. Lists must match exactly in order and length.
Accumulated graph nodes/edges are separate from current-selection paths and bit
mappings. A failed comparison reports the mismatched JSON field and saves its
actual graph. Normal runs never replace expected baselines.

Optional step fields: `wait_for` (default `q quit: `), `expected_file` (default
`expected/TEST_ID_stepN.json`), and `check_graph` (default true).
`timeout_seconds` limits each prompt wait and final exit wait.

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
