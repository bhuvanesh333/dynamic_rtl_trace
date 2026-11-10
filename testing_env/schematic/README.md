# Sequential graph tests

Each case runs in one continuous interactive session. It contains multiple steps, and each step contains a list of commands. Only the graph after the last command of each step is compared with that step's expected JSON. Intermediate commands are not separate comparisons. State carries across steps within a session. A step with `arguments` starts a fresh session using case arguments plus its overrides; end the preceding step with `q`. This supports different starting signals and directions inside one test case.

## Case format

```json
{
  "test_id": "TC001",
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
      "expected_file": "expected/TC001_signal.json"
    },
    {
      "checkpoint": "CP02",
      "inputs": ["bits 1", "q"],
      "description": "Switch to bit 1 and exit.",
      "expected_file": "expected/TC001_bit.json"
    }
  ]
}
```

Save cases as `testing_env/schematic/cases/TEST_ID/TEST_ID.json`. Each `steps[].inputs` must be a nonempty list of single-line commands. The final command of each session must be `q`. A following step must contain `arguments` to start another session. A step ending in `q` compares the last graph before quitting and checks the exit code. Other steps compare the graph produced after their last command, before the next step starts.

Each step has its own `expected_file`, defaulting to `expected/TEST_ID_stepN.json`. Paths must be distinct. Case-level `test_type` (for example `sanity`, `corner`, or `regression`) is displayed in the case report, all-test index, and main usage table. Optional `checkpoint`, `description`, and `comments` document each group. `wait_for` can be set at case or step level (default `q quit: `); the runner requires graph output at each prompt. Each prompt and final process exit has a separate timeout.

## Commands

Run from the project root:

```powershell
# Capture step-final graphs as a candidate for review
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --test-id TC001 --record
# After independently reviewing results/TC001/candidate_expected.json, approve it
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --test-id TC001 --approve
# Compare the entire workflow against its approved step expectations
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --test-id TC001
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --all
# Regenerate reports / start the comment-saving server
.\venv\Scripts\python.exe testing_env/schematic/scripts/generate_test_plan.py --all
.\venv\Scripts\python.exe testing_env/schematic/scripts/serve_reports.py
```

Recording is not a correctness check. Approval copies the reviewed step graphs without rerunning the application, and rejects a candidate if the case changed. Normal runs never overwrite approved expectations.

`results/TEST_ID/actual.json` and `expected.json` contain lists of `{step, graph}` snapshots, one per completed step. `candidate_expected.json` contains `graphs` and the case hash. `result.json` contains the overall status, per-step `checkpoints`, and input execution entries. The full conversation is retained in `console.log`; `mismatch.diff` contains comparison differences on failure. Expected objects can omit fields; arrays match in length and order. A failed step stops the workflow.

Reports show each step's commands and comparison status. Use `http://127.0.0.1:8765/reports/ALL_TEST_REPORTS.html` while the server runs to save comments and open RTL folders.

To navigate manually using only a case's arguments:

```powershell
.\venv\Scripts\python.exe main.py --config testing_env/schematic/cases/TC001/TC001.json --view paths
```

`main.py --config` does not execute saved inputs; use the runner for automated conversations.

Interactive direction changes are commands inside `steps[].inputs`, for example
`["backward", "2"]` or `["forward", "1"]`. They use the same process and accumulated
graph. Current mode and bits are preserved. `b` means navigation back and keeps
the active direction. TC001 instead uses two independent signal-mode sessions for forward and backward checks; other cases may exercise in-session direction switching.


## TC001: req_a_i netlist schematic checks

TC001 runs only the existing `main.py` / `rtl_netlist` Yosys backend. It does not use the Slang source tracer or an AST JSON.

| Checkpoint | Root | Direction | Expected result |
| --- | --- | --- | --- |
| CP01_FORWARD | `alu_top.req_a_i` | forward | Next visible load is `alu_top.operand_a_q`, through muxes and its register. Internal aliases yield two paths to the same endpoint. |
| CP02_BACKWARD | `alu_top.req_a_i` | backward | Only the root node; no incoming driver edges or paths, because this is a top-level input. |

Each session's initial display traces once to the next visible endpoints, automatically expanding hidden synthesized signals. `inputs: ["q"]` captures that display and exits; selecting `1` would navigate to the endpoint and trigger another expansion. This is one visible-signal trace step, not a single synthesized gate. Test 2 starts a fresh backward session from the same root and reuses the netlist generated by test 1.

```powershell
# Regenerate the netlist and compare both checkpoints against reviewed expectations
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --test-id TC001

# Manually explore the same netlist signal
.\venv\Scripts\python.exe main.py --config testing_env/schematic/cases/TC001/TC001.json --view paths

# Manually start the backward check
.\venv\Scripts\python.exe main.py --no-rerun-schematic --config testing_env/schematic/cases/TC001/TC001.json --direction backward --view paths
```

Expected files live in `testing_env/schematic/cases/TC001/expected/`. Full graph snapshots intentionally include synthesized cell/temporary-net identities, so a different Yosys/frontend build may require reviewing and refreshing the baselines. Recording alone is not a pass.
