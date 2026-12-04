# Focused RTL trace test orchestrator

Test the important signals and real next dependency queries needed to understand
each RTL design. Use the existing RTL source-location harness and report every
checkpoint in the same seven-column layout as the schematic orchestrator.

This file defines a test workflow. Creating or editing this file does not itself
authorize running tests. When asked to run it, complete the selected cases through
review, approval where needed, normal comparison and readable reports.

## Input

Process the workspace mappings below in order, one workspace at a time. Paths
are relative to the project root. These are the same design mappings used by
`testing_env/schematic/.agent/schematic_test_orchestrator.md`.

```json
{
  "rtl_workspaces": [
    {
      "workspace_id": "TC001",
      "rtl_workspace": "Design/test_designs/ALU/rtl",
      "output_dir": "Design/test_designs/ALU/yosys_file",
      "ast_file": "Design/test_designs/ALU/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC002",
      "rtl_workspace": "Design/test_designs/arithmetic/arithmetic_example/rtl",
      "output_dir": "Design/test_designs/arithmetic/arithmetic_example/yosys_file",
      "ast_file": "Design/test_designs/arithmetic/arithmetic_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC003",
      "rtl_workspace": "Design/test_designs/arithmetic/arithmetic_saturating_add/rtl",
      "output_dir": "Design/test_designs/arithmetic/arithmetic_saturating_add/yosys_file",
      "ast_file": "Design/test_designs/arithmetic/arithmetic_saturating_add/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC004",
      "rtl_workspace": "Design/test_designs/bitwise/bitwise_and/rtl",
      "output_dir": "Design/test_designs/bitwise/bitwise_and/yosys_file",
      "ast_file": "Design/test_designs/bitwise/bitwise_and/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC005",
      "rtl_workspace": "Design/test_designs/bitwise/bitwise_not/rtl",
      "output_dir": "Design/test_designs/bitwise/bitwise_not/yosys_file",
      "ast_file": "Design/test_designs/bitwise/bitwise_not/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC006",
      "rtl_workspace": "Design/test_designs/bus_operations/bus_indexed_slice/rtl",
      "output_dir": "Design/test_designs/bus_operations/bus_indexed_slice/yosys_file",
      "ast_file": "Design/test_designs/bus_operations/bus_indexed_slice/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC007",
      "rtl_workspace": "Design/test_designs/bus_operations/bus_operations_example/rtl",
      "output_dir": "Design/test_designs/bus_operations/bus_operations_example/yosys_file",
      "ast_file": "Design/test_designs/bus_operations/bus_operations_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC008",
      "rtl_workspace": "Design/test_designs/case_statement/case_priority_encoder/rtl",
      "output_dir": "Design/test_designs/case_statement/case_priority_encoder/yosys_file",
      "ast_file": "Design/test_designs/case_statement/case_priority_encoder/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC009",
      "rtl_workspace": "Design/test_designs/case_statement/case_statement_example/rtl",
      "output_dir": "Design/test_designs/case_statement/case_statement_example/yosys_file",
      "ast_file": "Design/test_designs/case_statement/case_statement_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC010",
      "rtl_workspace": "Design/test_designs/combinational/combinational_decoder/rtl",
      "output_dir": "Design/test_designs/combinational/combinational_decoder/yosys_file",
      "ast_file": "Design/test_designs/combinational/combinational_decoder/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC011",
      "rtl_workspace": "Design/test_designs/combinational/combinational_example/rtl",
      "output_dir": "Design/test_designs/combinational/combinational_example/yosys_file",
      "ast_file": "Design/test_designs/combinational/combinational_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC012",
      "rtl_workspace": "Design/test_designs/comparison/comparison_example/rtl",
      "output_dir": "Design/test_designs/comparison/comparison_example/yosys_file",
      "ast_file": "Design/test_designs/comparison/comparison_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC013",
      "rtl_workspace": "Design/test_designs/comparison/comparison_range_check/rtl",
      "output_dir": "Design/test_designs/comparison/comparison_range_check/yosys_file",
      "ast_file": "Design/test_designs/comparison/comparison_range_check/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC014",
      "rtl_workspace": "Design/test_designs/concatenation/concatenation_byte_swap/rtl",
      "output_dir": "Design/test_designs/concatenation/concatenation_byte_swap/yosys_file",
      "ast_file": "Design/test_designs/concatenation/concatenation_byte_swap/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC015",
      "rtl_workspace": "Design/test_designs/concatenation/concatenation_example/rtl",
      "output_dir": "Design/test_designs/concatenation/concatenation_example/yosys_file",
      "ast_file": "Design/test_designs/concatenation/concatenation_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC016",
      "rtl_workspace": "Design/test_designs/conditional/conditional_example/rtl",
      "output_dir": "Design/test_designs/conditional/conditional_example/yosys_file",
      "ast_file": "Design/test_designs/conditional/conditional_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC017",
      "rtl_workspace": "Design/test_designs/conditional/conditional_priority/rtl",
      "output_dir": "Design/test_designs/conditional/conditional_priority/yosys_file",
      "ast_file": "Design/test_designs/conditional/conditional_priority/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC018",
      "rtl_workspace": "Design/test_designs/continuous_assignment/continuous_assignment_example/rtl",
      "output_dir": "Design/test_designs/continuous_assignment/continuous_assignment_example/yosys_file",
      "ast_file": "Design/test_designs/continuous_assignment/continuous_assignment_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC019",
      "rtl_workspace": "Design/test_designs/continuous_assignment/continuous_assignment_open_drain/rtl",
      "output_dir": "Design/test_designs/continuous_assignment/continuous_assignment_open_drain/yosys_file",
      "ast_file": "Design/test_designs/continuous_assignment/continuous_assignment_open_drain/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC020",
      "rtl_workspace": "Design/test_designs/fsm/fsm_example/rtl",
      "output_dir": "Design/test_designs/fsm/fsm_example/yosys_file",
      "ast_file": "Design/test_designs/fsm/fsm_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC021",
      "rtl_workspace": "Design/test_designs/fsm/fsm_request_ack/rtl",
      "output_dir": "Design/test_designs/fsm/fsm_request_ack/yosys_file",
      "ast_file": "Design/test_designs/fsm/fsm_request_ack/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC022",
      "rtl_workspace": "Design/test_designs/function_task/function_task_example/rtl",
      "output_dir": "Design/test_designs/function_task/function_task_example/yosys_file",
      "ast_file": "Design/test_designs/function_task/function_task_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC023",
      "rtl_workspace": "Design/test_designs/function_task/function_task_nibble_flags/rtl",
      "output_dir": "Design/test_designs/function_task/function_task_nibble_flags/yosys_file",
      "ast_file": "Design/test_designs/function_task/function_task_nibble_flags/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC024",
      "rtl_workspace": "Design/test_designs/hierarchy/hierarchy_example/rtl",
      "output_dir": "Design/test_designs/hierarchy/hierarchy_example/yosys_file",
      "ast_file": "Design/test_designs/hierarchy/hierarchy_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC025",
      "rtl_workspace": "Design/test_designs/hierarchy/hierarchy_nested/rtl",
      "output_dir": "Design/test_designs/hierarchy/hierarchy_nested/yosys_file",
      "ast_file": "Design/test_designs/hierarchy/hierarchy_nested/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC026",
      "rtl_workspace": "Design/test_designs/logical/logical_alarm/rtl",
      "output_dir": "Design/test_designs/logical/logical_alarm/yosys_file",
      "ast_file": "Design/test_designs/logical/logical_alarm/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC027",
      "rtl_workspace": "Design/test_designs/logical/logical_example/rtl",
      "output_dir": "Design/test_designs/logical/logical_example/yosys_file",
      "ast_file": "Design/test_designs/logical/logical_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC028",
      "rtl_workspace": "Design/test_designs/loops/loops_bit_reverse/rtl",
      "output_dir": "Design/test_designs/loops/loops_bit_reverse/yosys_file",
      "ast_file": "Design/test_designs/loops/loops_bit_reverse/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC029",
      "rtl_workspace": "Design/test_designs/loops/loops_example/rtl",
      "output_dir": "Design/test_designs/loops/loops_example/yosys_file",
      "ast_file": "Design/test_designs/loops/loops_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC030",
      "rtl_workspace": "Design/test_designs/memory/memory_example/rtl",
      "output_dir": "Design/test_designs/memory/memory_example/yosys_file",
      "ast_file": "Design/test_designs/memory/memory_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC031",
      "rtl_workspace": "Design/test_designs/memory/memory_sync_rom/rtl",
      "output_dir": "Design/test_designs/memory/memory_sync_rom/yosys_file",
      "ast_file": "Design/test_designs/memory/memory_sync_rom/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC032",
      "rtl_workspace": "Design/test_designs/multi_module/multi_module_example/rtl",
      "output_dir": "Design/test_designs/multi_module/multi_module_example/yosys_file",
      "ast_file": "Design/test_designs/multi_module/multi_module_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC033",
      "rtl_workspace": "Design/test_designs/multi_module/multi_module_parallel/rtl",
      "output_dir": "Design/test_designs/multi_module/multi_module_parallel/yosys_file",
      "ast_file": "Design/test_designs/multi_module/multi_module_parallel/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC034",
      "rtl_workspace": "Design/test_designs/parameter_generate/parameter_generate_example/rtl",
      "output_dir": "Design/test_designs/parameter_generate/parameter_generate_example/yosys_file",
      "ast_file": "Design/test_designs/parameter_generate/parameter_generate_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC035",
      "rtl_workspace": "Design/test_designs/parameter_generate/parameter_generate_lane_pairs/rtl",
      "output_dir": "Design/test_designs/parameter_generate/parameter_generate_lane_pairs/yosys_file",
      "ast_file": "Design/test_designs/parameter_generate/parameter_generate_lane_pairs/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC036",
      "rtl_workspace": "Design/test_designs/sequential/DFF/rtl",
      "output_dir": "Design/test_designs/sequential/DFF/yosys_file",
      "ast_file": "Design/test_designs/sequential/DFF/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC037",
      "rtl_workspace": "Design/test_designs/sequential/sequential_counter/rtl",
      "output_dir": "Design/test_designs/sequential/sequential_counter/yosys_file",
      "ast_file": "Design/test_designs/sequential/sequential_counter/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC038",
      "rtl_workspace": "Design/test_designs/shift/shift_arithmetic/rtl",
      "output_dir": "Design/test_designs/shift/shift_arithmetic/yosys_file",
      "ast_file": "Design/test_designs/shift/shift_arithmetic/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC039",
      "rtl_workspace": "Design/test_designs/shift/shift_example/rtl",
      "output_dir": "Design/test_designs/shift/shift_example/yosys_file",
      "ast_file": "Design/test_designs/shift/shift_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC040",
      "rtl_workspace": "Design/test_designs/signedness/signedness_example/rtl",
      "output_dir": "Design/test_designs/signedness/signedness_example/yosys_file",
      "ast_file": "Design/test_designs/signedness/signedness_example/yosys_file/ast_source.json"
    },
    {
      "workspace_id": "TC041",
      "rtl_workspace": "Design/test_designs/signedness/signedness_signed_multiply/rtl",
      "output_dir": "Design/test_designs/signedness/signedness_signed_multiply/yosys_file",
      "ast_file": "Design/test_designs/signedness/signedness_signed_multiply/yosys_file/ast_source.json"
    }
  ]
}
```

- `workspace_id` identifies a design in the plan and report, not a harness case
  folder. It does not reserve or rename an `RT` case ID.
- `rtl_workspace` contains the source RTL. `output_dir` is the supplied shared
  output directory; its name `yosys_file` does not make this a schematic test.
- `ast_file` is the Slang export used by the RTL backend. Do not use `netlist.json`
  as an RTL trace input.
- Validate the RTL paths, output mappings and elaborated top before creating a
  case. Report missing sources without guessing a replacement workspace.
- Inspect existing cases first. Associate them with their actual workspace, top
  and AST; never repurpose an occupied case folder or overwrite another design's
  AST. Different cases may share one workspace's matching AST and SQLite cache.

## Read the current workflow first

Read these files before planning a run:

- `rtl_trace/README.md`, `testing_env/rtl_trace/README.md` and `data/README.md`.
- `main.py`, especially `run_rtl_trace()`, and `configuration.py`.
- `rtl_trace/cli/query.py`, especially `source_matches()` and `print_report()`.
- `testing_env/rtl_trace/scripts/run_rtl_tests.py` and
  `testing_env/rtl_trace/scripts/generate_test_plan.py`.

Use the focused scope in this file when older examples describe broader testing.
Read the relevant RTL, exported AST, assignment/access records and analysis issues
before deciding what a query should return. A captured report alone is not an
independent oracle.

## Actual RTL query behavior

The RTL CLI produces one report and exits. Each saved checkpoint is a separate
`main.py` process. Checkpoints do not share a current selection or navigation
history. Follow dependencies by issuing the next real source-location query.

- Every query requires `file`, `line` and `column`; line and column are positive,
  one-based integers. An optional `module` filters source matches.
- Read the current source text and matching AST to choose exact token positions.
  Do not copy a README's old line numbers or use the printed row number as a
  source column. Expression end columns are exclusive.
- Module, instance, scope, qualified signal, declaration, type and port direction
  identify a match. Keep all repeated/generated instance matches separate.
- `--signal-name` selects schematic signals. It is not an RTL query selector.
  Do not invent `--source-index`, `--instance`, `--scope`, bit-selection or
  interactive RTL navigation flags.
- Schematic commands `cells`, numeric path selection, `b`, `r`, `bits`, `signal`
  and `q` are not RTL stdin commands. Do not send them to an RTL checkpoint.
- Set RTL tracing on and schematic/source-to-schematic routing off. The existing
  runner constructs a standalone RTL command without loading `data/input.json`.
  For manual commands that load that config, explicitly pass
  `--no-rtl-to-schematic --no-schematic --ast` to keep the run in RTL reporting.

### Source position changes the report

Match the implemented CLI behavior, not just the complete semantic edge list:

1. Forward from a declaration reports the same signal's actual use locations.
   This is a declaration-to-use lookup, not a dependency to a different signal.
2. Re-query an actual use token to inspect the loads driven by that occurrence.
3. When the selected source line matches a dependency's assignment, backward
   reports retain its `data` and `selection` edges. Forward data tracing continues
   from a value reference and stops at an element index or range bound.
   Do not label an index as the output data source.
4. A forward query on a `control` or `event` reference can report
   no dependencies because that reference guards or clocks other statements.
   Do not mislabel this as proof that the signal has no loads anywhere.
   A `selection` occurrence has no next forward data source; its structural
   relationship remains available in the semantic index and backward reports.
5. A backward report starts at the selected signal and shows its next drivers.
   Select the reported driver's real declaration or relevant use location for
   the next query, keeping the intended source context explicit.

Use `SemanticIndex.dependencies()`, `assignments_for()`, `accesses()`, `uses()` and
`issues()` as supporting evidence when a filtered CLI report needs explanation.
Full-index data, control, event and selection relationships must stay distinct
from the subset actually printed for a selected occurrence.

## Focused scope and required next queries

Read each design and choose the smallest useful set of important signals,
normally two to four top-level signals. Prioritize a main data/request input and
the main result/response/state output. Add a control signal only for a concrete
RTL-based reason. Record the selected source tokens and why each signal matters.

Create or reuse one forward and one backward case per selected signal. The normal
new-case plan is `2 × selected signals`; each case may contain several source
queries. Keep direction fixed within a regular case. No separate bit-mode or
interactive mode-switch suite exists for this backend.

For each selected signal and direction:

1. Capture the initial source-location report, including every match and every
   displayed dependency/use record.
2. If a forward declaration report lists use locations, choose a meaningful
   actual use and query its exact token in a separate checkpoint. A report that
   only lists the declaration's uses does not complete next dependency coverage.
3. If a report reaches a next signal, issue a separate query at that endpoint's
   actual source location. Assert its resolved identity; do not keep querying the
   original signal and call it next traversal. When an endpoint declaration only
   lists its uses, query one real use to continue that dependency.
4. Follow one more meaningful dependency when available, preferably across a
   hierarchy or register assignment. Two dependency hops are enough; declaration
   to use lookups are selection steps, not extra dependency hops. Capture the
   reached endpoint's own report before returning to the original selector,
   including when that endpoint is terminal. Stop at a
   proven terminal, a repeated signal/context, an unresolved source position or
   a relevant unsupported construct. Do not force a cycle or walk every branch.
5. After a nonempty chain, re-query the original selector once in a final
   checkpoint to verify a consistent root report from the unchanged source/AST.
   This is an independent root query, not interactive back/root navigation and
   not proof that the CLI retained in-memory history.
6. A genuinely empty initial report can use one checkpoint. Explain whether it
   is a filtered control/event occurrence, a constant write, an unconnected port,
   a source with no uses, or an analysis limitation. Check writes and issues
   before concluding that there is no next dependency.

Prefer the preceding capture's explicit `Next source` and `Next module` for the
next selector, verifying them against source tokens and AST occurrences. The
numeric `Next source index` is cache metadata, not an accepted CLI selector.
Keep suggested locations distinct from selectors actually executed by an
existing case. Match the endpoint's qualified identity, module and
instance context to the next report. A repeated module definition may yield
several next matches; retain all results and document the particular branch
being followed. Do not discard unrelated matches to make a comparison pass.

No arbitrary checkpoint quota is required. A case containing only an initial
lookup is insufficient when a real next query is available. Review every
displayed parallel dependency in each captured report, while following only a
representative chain. Keep a short coverage record mapping original signal and
direction to case, checkpoints, next selectors and any terminal/blocked reason.

## AST reuse and source freshness

Reuse a valid matching `ast_source.json` and its completed SQLite indexes. Check
the source revision, compilation inputs, top and source paths before reuse;
SQLite's AST file signature does not establish that the RTL source is current.
Resolve exported relative source paths from the AST directory; resolve query
file arguments from the project root. Do not silently remap foreign absolute
paths or relabel an old export as current.

Use `arguments.slang: false` and an explicit `arguments.ast_file` for normal
queries. Generate once per workspace only when the export is missing or proven
stale, using the configured standalone Slang environment. One example is:

```bash
./venv/bin/python main.py --ast --rerun-ast --no-schematic --no-rtl-to-schematic --rtl-workspace Design/test_designs/sequential/DFF/rtl --output-dir Design/test_designs/sequential/DFF/yosys_file --top top_module_dff --source-file Design/test_designs/sequential/DFF/rtl/dff.sv --source-line 13 --source-column 13 --module dff_example --direction backward
```

Verify these token coordinates before using the example. Preserve a valid old
export if generation fails and report the failure; do not compare a stale AST as
if it described the new source. Do not set `slang: true` on every step or use
`--regenerate-ast` across all cases merely to refresh test output.

## Existing work and case identity

Cases use the existing RTL harness layout, not schematic workspace folders:

```text
testing_env/rtl_trace/
    .agent/rtl_trace_test_orchestrator.md
    cases/RT123/
        RT123.json
        expected/
            RT123_CP01.json
            RT123_CP02.json
    results/RT123/
        candidate_expected.json
        actual.json
        expected.json
        result.json
        console.log
        mismatch.diff
    reports/RT123/TEST_PLAN.html
```

`RT123` is an illustrative ID. Allocate the next free `RT` ID after discovering
existing folders. The folder, filename stem and `test_id` must agree. IDs are
global in this harness; it has no schematic `--test-folder` selector. Maintain a
plan mapping each case to its workspace, selected signal and direction.

- Preserve valid cases, IDs, checkpoint IDs, approved baselines and comments.
  Do not re-record or re-approve unchanged cases during a normal rerun.
- Add only missing focused cases. If an existing case lacks real next queries,
  add a small companion by default. If the user explicitly requests updating all
  original cases, extend those cases in place, preserve existing identities and
  unaffected expectations, and record why each changed.
- When appending next queries, keep the original checkpoint's selector and
  expected report unchanged when still valid. Give new checkpoints unique IDs
  and distinct expected paths inside that case's `expected/` directory.
- Put workspace, output, AST and generation settings at case level. The runner
  permits step argument overrides, but do not switch workspaces, exports or tops
  inside a focused case.
- Read a legacy description critically: forward means uses/loads; backward
  means drivers. Do not perpetuate a reversed DRIVER/LOAD label in new coverage.
- Run selected case IDs individually. Use `--all` only when the user requested
  all existing cases and the discovered inventory matches that authorized scope.
  Reused results are `REUSED`; fresh results require a new normal comparison.

## Case fields and expectations

Use the existing `arguments`, `steps[].select`, `steps[].direction`,
`steps[].description` and `steps[].expected_file` fields. A case may add
`coverage_ids` or other documentary metadata, but the current runner does not
enforce schematic `suite`, `expected_state` or `expected_cell_views` assertions.
Put enforceable identity and result expectations in the approved report JSON;
independently verify the relationship between successive selectors.

For newly reviewed cases, prefer the full parsed report over a bare dependency
list. It can assert `exit_code`, resolved `matches`, qualified signal, instance,
module, type, port direction, declaration and each dependency's role, declaration,
use locations, `via_kind` and `via`. Port direction is different from the query's
forward/backward direction; include both in the readable state assertions.

Existing short-list baselines are supported. They compare endpoint records from
all matches, but do not assert the selected root identity or index summary.
Verify that omitted identity separately when reusing them; do not claim those
fields were automatically asserted. Do not weaken full expectations into short
lists to hide a mismatch.

The parser omits cache-dependent source index IDs, Slang addresses and raw AST
node IDs. Do not baseline them as stable identities. Preserve distinct records
for different roles, assignments or repeated instances even when their names
match. Array comparison is order-independent with exact multiplicity; do not
deduplicate actual entries to force a match.

## Execution and approval

1. Validate mappings and inventory existing cases and approved expectations.
   Inspect actual RTL/source tokens and create the focused plan before execution.
2. Validate or generate the matching AST once. Walk each proposed next query with
   `main.py` at its actual source location and capture the complete console text.
3. Author missing cases or authorized updates using real next selectors and
   source/AST evidence. Preserve valid unrelated work.
4. For one new or changed case, record, independently review, approve that same
   unchanged candidate, then run a normal comparison:

```bash
./venv/bin/python testing_env/rtl_trace/scripts/run_rtl_tests.py --test-id RT123 --record
./venv/bin/python testing_env/rtl_trace/scripts/run_rtl_tests.py --test-id RT123 --approve
./venv/bin/python testing_env/rtl_trace/scripts/run_rtl_tests.py --test-id RT123
```

Replace the illustrative ID with the selected real case. Do not bulk-record or
bulk-approve. Existing unchanged cases need only normal comparison for a fresh
run. When asked to run all cases, execute every discovered authorized case and
give each a fresh status; do not substitute previous results.

Before approval, manually verify that `candidate_expected.json` has the current
case hash and exactly one `reports[]` entry per planned checkpoint, numbered in
order. Review every report's exit code, matches, selector, identity and paths
against RTL/raw AST and relevant assignment/access records. Record the review
and candidate hash; verify the hash is unchanged before approval.

The current recording path can capture a failed query and still mark the step
`RECORDED`. Its approval function does not independently establish correctness or
complete checkpoint coverage. For normal focused cases require `exit_code: 0`,
no `error`, the intended nonempty match set and complete expected records before
approval. Empty `dependencies` can be valid; missing selected-signal matches are
not a successful empty dependency check. Never approve a failure as a new normal
baseline, hand-edit approved expected files or silently accept a mismatch.

A fresh `PASS` requires normal comparison success, a fresh `PASS` in
`result.json`, every planned checkpoint captured and passed, and an empty
`mismatch.diff`. Independently confirm successful expected exit codes and the
next-selector relationships; comparison of a partial baseline alone is not proof
of those properties. Mark checkpoints after a failure `NOT_RUN` in the supplemental
report, even though this runner may omit them from `result.json`.

## Required checkpoint report

Report the workspace, selected signals and reasons, case results, issues and
links to cases, AST/source evidence, approved expectations, actual captures,
console logs and HTML reports. Show the complete table below for every selected
case, with one row per planned checkpoint, in execution order:

| Checkpoint | Direction | Input source | Output source | Next trace | Description | Final comparison |
| --- | --- | --- | --- | --- | --- | --- |

- **Checkpoint:** the preserved checkpoint ID, such as `CP01`.
- **Direction:** the actual `forward` or `backward` query direction.
- **Input source:** every matched qualified signal and the selected
  `file:line:column`, exact RTL line, highlighted token and module. This is the
  query input location, including when the query is backward.
- **Output source:** every returned driver/load or use record, with its qualified
  signal, role, declaration location and RTL line, all reported use locations and
  lines, and linking assignment/port kind, location and RTL line. Distinguish a
  declaration-to-use lookup from a dependency to another signal.
- **Next trace:** an actually executed next checkpoint, its qualified signal,
  selector, source line and query kind. Associate it using saved `follow_from`
  evidence and actual captures. Unselected output records are source evidence,
  not evidence that an additional query was executed.
- **Description:** the checked behavior, such as declaration lookup, use lookup,
  next driver/load, hierarchy crossing or independent root re-query.
- **Final comparison:** the captured checkpoint result: `PASS`, `FAIL`, `REUSED`,
  `BLOCKED`, `STALE` or `NOT_RUN`, with evidence for limitations and failures.
  Blocked captures must not be shown as compared passes.

Generate clean static reports with
`testing_env/rtl_trace/scripts/generate_test_plan.py --all`. Do not include
Comments columns, comment editors, Save controls or comment-handling JavaScript
in case reports or summary indexes. Keep case metadata and existing saved user
notes intact; this requirement concerns the rendered reports.

Use one physical Markdown line per row. Escape literal pipes as `\|` and use
`<br>` within cells. Preserve every output record and its distinct role and source
locations. Keep full approved expectations and manual selector checks in their
case/review artifacts, with links for inspection. Do not imply documentary case
fields are automatically asserted by the runner.

### Source line details for the next trace

Keep the input/output source columns above and make source evidence readable inside their cells.
For every queried location and reported dependency, include:

- The selected `file:line:column`, exact source line and queried token.
- The endpoint's declaration location and declaration line.
- Every reported use location and its source line.
- The linking assignment or port connection's location and source line.
- For a next query that was actually executed, its checkpoint ID, signal,
  direction, exact selector, source line and actual command or console link.

Use the saved `follow_from`/next-query evidence and actual reports to associate a
next checkpoint with the displayed record. Distinguish declaration, use and
assignment positions: an endpoint declaration is not automatically the selector
used by the next query. Label unselected records as available source evidence;
do not claim they were traversed. Explain a terminal or stopped chain explicitly.

Link Markdown source locations to the real source file and line. HTML reports
may use generated source viewers with line anchors and highlighted tokens so the
links work when opened locally. Preserve full paths and one-based columns, even
when the filename is shortened for display. A compact per-case source-detail JSON
and source trace table may supplement the checkpoint table.

Check the source hash against the revision used by the capture before quoting
current file contents. If it changed, mark the snippets stale or unavailable;
do not silently attach new source text to old trace results. Presentation-only
updates do not require re-recording, re-approval or rerunning unchanged cases.

### Readable path formats

Represent only the report produced by the current query:

- Forward dependency: `selected signal -> [role; via_kind at file:line:column]
  -> reported target`.
- Backward dependency: `selected signal <- [role; via_kind at file:line:column]
  <- reported driver`. Keep the selected signal first so query direction stays
  clear; the underlying data dependency still runs from driver to target.
- Forward declaration use: `selected signal (declared at location) -> [role;
  used at location] -> same signal occurrence`. Do not manufacture an assignment
  edge or different target when the report only lists uses.
- Add each endpoint's `declared at` and all its reported `used at` locations to
  its path entry. Keep port input/output relationships and data/control/event/
  selection roles distinct. No schematic cells exist in these RTL paths.
- For an executed matched signal with no returned records, show
  `selected signal -> No dependencies reported` and its source/issue explanation.
  For no matched signal, report the lookup failure explicitly. For an unexecuted
  checkpoint, use `NOT_RUN` in both path and comparison columns.

Never prepend a previous checkpoint's route to the current result. A separate
optional chain summary may connect already verified checkpoints, but label it
as a cross-query summary. Keep approved expected paths separate from actual
captured paths; show both with source evidence for a mismatch.

The standard HTML report generator renders the input/output source table from
case selectors and actual captures, and refreshes the summary and workspace
reports. Source presentation does not add comparison assertions to the runner.
Keep report formatting changes in the generator; do not change test comparison
logic or approved expectations merely to change presentation.

## Illustrative DFF next query sequence

Verify these locations against the current `dff.sv` and matching AST before use.
This example is not an executed test or a reservation of a case ID:

| Checkpoint | Direction | Input source | Output source | Next trace | Description | Final comparison |
| --- | --- | --- | --- | --- | --- | --- |
| CP01 | forward | `top_module_dff.a`<br>`Design/test_designs/sequential/DFF/rtl/dff.sv:21:24` | NOT_RUN | NOT_RUN | Query the primary input declaration. | NOT_RUN |
| CP02 | forward | `top_module_dff.a`<br>`Design/test_designs/sequential/DFF/rtl/dff.sv:29:12` | NOT_RUN | NOT_RUN | Query the parent-side input connection use. | NOT_RUN |
| CP03 | forward | `top_module_dff.u_dff.a`<br>`Design/test_designs/sequential/DFF/rtl/dff.sv:5:24` | NOT_RUN | NOT_RUN | Query the reached child input declaration. | NOT_RUN |
| CP04 | forward | `top_module_dff.u_dff.a`<br>`Design/test_designs/sequential/DFF/rtl/dff.sv:13:18` | NOT_RUN | NOT_RUN | Query the RHS a token in q <= a. | NOT_RUN |
| CP05 | forward | `top_module_dff.u_dff.q`<br>`Design/test_designs/sequential/DFF/rtl/dff.sv:13:13` | NOT_RUN | NOT_RUN | Query the reached q token and inspect its output connection. | NOT_RUN |
| CP06 | forward | `top_module_dff.a`<br>`Design/test_designs/sequential/DFF/rtl/dff.sv:21:24` | NOT_RUN | NOT_RUN | Re-query the original primary input. | NOT_RUN |

These are planned input locations, not executed results. Fill output source and
next-trace details from actual captures after review and normal comparison.

## Limits and boundaries

RTL extraction is conservative at whole-signal level. Exact bit dependencies,
interactive navigation, value simulation, cycle timing and implicit register hold
edges are not implemented. Function/task calls, case/loop semantics, initializers,
inout/ref ports and unresolved constructs can produce issues or incomplete
dependencies. Inspect issues affecting the selected path; do not approve an
incomplete result as proof of the intended unsupported behavior. A constant write
can have assignment/access evidence without any incoming data-signal edge.

Do not expand this run into all-port, all-bit, invalid-input, synthesis-failure,
cache-recovery or exhaustive regression coverage unless explicitly requested or
needed to reproduce a concrete selected-path issue. Existing API unit tests in
`tests/test_rtl_trace.py` cover separate backend concerns; they do not replace
source-location case comparisons or next-query execution.

During execution, edit only selected RTL test cases and generated test artifacts,
or necessary AST exports at their supplied paths. Write expected files only
through reviewed `--approve`. Do not edit RTL, application code, harness scripts,
schematic artifacts or this instruction file as a side effect of a test run.
Report application/harness defects with concrete evidence. Instruction maintenance
and test execution are separate tasks.
