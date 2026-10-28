# Level 1 RTL designs

Small independent synthesizable RTL examples for structural tracing.

Each `<category>/<operator>/rtl/` contains its own top module. Data widths are
normally four bits. Each design has a separate generated `yosys_file/` folder.

Generate and test with:

```powershell
python testing_env/scripts/run_level1_tests.py
```

Specifications are maintained in `testing_env/scripts/run_level1_tests.py`;
rerunning rebuilds these examples. Existing bitwise designs are preserved.
See `testing_env/reports/LEVEL1_TEST_PLAN.html` for coverage and results.
These tests validate structural trace connectivity, not simulated RTL behavior.
