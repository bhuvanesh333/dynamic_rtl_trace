# RTL trace tests

Scripted tests for `rtl_trace` (Slang AST, SQLite index, source-location query), laid out
like the [schematic](../schematic/README.md) suite: cases, approved expected files,
`--record` / `--approve` workflow, results and HTML reports.

Each checkpoint is one `main.py` run. The runner selects a signal by
`file:line:column`, runs the query forward or backward, parses the console report and
compares it with the approved expected JSON. Index IDs, AST node IDs and Slang addresses
are not compared because they change per AST.

## Case format

```json
{
  "test_id": "RT001",
  "test_type": "sanity",
  "title": "...",
  "description": "...",
  "arguments": {
    "slang": false,
    "rtl_workspace": "Design/test_designs/sequential/DFF/rtl",
    "output_dir": "Design/test_designs/sequential/DFF/yosys_file",
    "top": "top_module_dff",
    "ast_file": "Design/test_designs/sequential/DFF/yosys_file/ast_source.json"
  },
  "timeout_seconds": 120,
  "steps": [
    {
      "checkpoint": "CP01_Q_BACKWARD",
      "select": {"file": "Design/test_designs/sequential/DFF/rtl/dff.sv", "line": 14, "column": 13, "module": "dff_example"},
      "direction": "backward",
      "description": "...",
      "expected_file": "expected/RT001_CP01_q_backward.json"
    }
  ]
}
```

Save cases as `testing_env/rtl_trace/cases/TEST_ID/TEST_ID.json` (`TEST_ID` starts with `RT`).

| Field | Meaning |
| --- | --- |
| `arguments.slang` | `false` reuses `ast_file`; `true` regenerates the AST with Slang from `rtl_workspace`/`output_dir`/`top` (needs the Slang environment). A step can override arguments. |
| `steps[].select` | `file`, `line` and `column` (positive integers) are required; `module` is optional. |
| `steps[].direction` | `forward` (loads) or `backward` (drivers). |
| `steps[].expected_file` | Distinct per step; defaults to `expected/TEST_ID_stepN.json`. |
| `test_type`, `checkpoint`, `description` | Shown in the reports. |

Steps are independent runs and do not share state. A failed step stops the case.

## Expected report

```json
{
  "exit_code": 0,
  "index": {"instances": 2, "signals": 12, "assignments": 8, "issues": 0},
  "matches": [
    {
      "instance": "top_module_dff.u_dff",
      "signal": "top_module_dff.u_dff.q",
      "declared": "Design/test_designs/sequential/DFF/rtl/dff.sv:7:24",
      "dependencies": [
        {"signal": "top_module_dff.u_dff.a", "role": "data",
         "declared": "Design/test_designs/sequential/DFF/rtl/dff.sv:6:24",
         "used": ["Design/test_designs/sequential/DFF/rtl/dff.sv:14:18"],
         "via_kind": "assignment", "via": "Design/test_designs/sequential/DFF/rtl/dff.sv:14:13"}
      ]
    }
  ]
}
```

Each entry in `dependencies` is an **end signal** with its source info: `declared`
(where it is declared), `used` (where it appears in the linking statement), and `via`
(the assignment or port connection). When a signal has several drivers or loads, list one
entry per end signal; entries may be written in any order but the count must match.
Expected objects may omit fields, so a hand-written file can check only `signal` and
`declared`. A failed query has an
`error` text and `exit_code` 1. Paths are repo-relative with forward slashes.

Captured endpoint records also include `next_source` and `next_module`, parsed
from the CLI's explicit next-query fields. `next_source` is a verified
`file:line:column` or `null` when the export lacks a usable endpoint position.
The numeric `Next source index` remains console metadata and is not baselined.
Reports distinguish a suggested next query from a next checkpoint actually
executed by the saved case.

### Short form: list of next drivers/loads

An expected file may be just a JSON list. It is compared with the end signals of all
matches (backward = next drivers, forward = next loads), in any order, and a failed query
fails the step. Example (`RT001`):

```json
[
  {"signal": "top_module_dff.u_dff.a",
   "declared": "Design/test_designs/sequential/DFF/rtl/dff.sv:6:24",
   "used": ["Design/test_designs/sequential/DFF/rtl/dff.sv:14:18"],
   "via": "Design/test_designs/sequential/DFF/rtl/dff.sv:14:13"}
]
```

## Commands

Run from the project root:

```powershell
# Capture candidate reports for review (not a correctness check)
.\venv\Scripts\python.exe testing_env/rtl_trace/scripts/run_rtl_tests.py --test-id RT001 --record
# After reviewing results/RT001/candidate_expected.json, approve it
.\venv\Scripts\python.exe testing_env/rtl_trace/scripts/run_rtl_tests.py --test-id RT001 --approve
# Compare against approved expectations
.\venv\Scripts\python.exe testing_env/rtl_trace/scripts/run_rtl_tests.py --test-id RT001
.\venv\Scripts\python.exe testing_env/rtl_trace/scripts/run_rtl_tests.py --all
# Regenerate each case's AST with Slang in its first step
.\venv\Scripts\python.exe testing_env/rtl_trace/scripts/run_rtl_tests.py --all --regenerate-ast
# Regenerate reports / serve reports locally (port 8766)
.\venv\Scripts\python.exe testing_env/rtl_trace/scripts/generate_test_plan.py --all
.\venv\Scripts\python.exe testing_env/rtl_trace/scripts/serve_reports.py
```

Approval copies the reviewed reports without rerunning the application and rejects a
candidate if the case changed. Normal runs never overwrite approved expectations.
`results/TEST_ID/` holds `actual.json`, `expected.json`, `result.json`, `console.log`
and, on failure, `mismatch.diff`. Reports are written to `reports/`; open
`http://127.0.0.1:8766/reports/ALL_TEST_REPORTS.html` while the server runs.

Each checkpoint report shows `Checkpoint`, `Direction`, `Input source`,
`Output source`, `Next trace`, `Description` and `Final comparison`. Input source
shows the actual selected file, line, column and RTL statement. Output source
shows every returned signal's declaration, uses and linking assignment or port
statement, with source lines. Next trace links to a checkpoint that was actually
executed. Source links open a local viewer with line anchors and highlighted
tokens. Regeneration uses existing captures and preserves test cases and approved
expectations. Reports are static and have no comment editing controls.

## Cases

| Case | Type | Covers |
| --- | --- | --- |
| RT001 | sanity | DFF: backward from a register target and its source, port-input forward, `assign` backward/forward, port-output backward; exact declaration, use and assignment positions |
| RT002 | corner | Constant assignment (no dependency), wrong module filter and line outside the file (error, exit code 1) |

The DFF design and its AST are generated locally (`Design/test_designs/sequential/DFF` is
not tracked by git). Create the AST first with `python main.py --config data/input.json --ast`,
or run the suite with `--regenerate-ast`.

Limits: DFF only. Generate blocks, instance arrays, `case`/loops, the ALU design and
OpenTitan have no cases yet.
