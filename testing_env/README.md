# Testing environment

Two independent test suites, one per workflow:

| Folder | Covers | Style |
| --- | --- | --- |
| [schematic/](schematic/README.md) | `rtl_netlist` Yosys schematic navigation | Scripted interactive sessions; step-final graph JSON compared with approved expectations |
| [rtl_trace/](rtl_trace/README.md) | `rtl_trace` Slang source-location lookup | Same layout (cases, expected, `--record`/`--approve`, reports); each step is one `main.py` run whose parsed report, with exact line:column, is compared |

Run from the project root:

```powershell
# Schematic graph tests
.\venv\Scripts\python.exe testing_env/schematic/scripts/run_graph_tests.py --all

# RTL trace tests
.\venv\Scripts\python.exe testing_env/rtl_trace/scripts/run_rtl_tests.py --all
```
