# Dynamic RTL trace

Explore synthesized signal and cell connectivity through the Yosys netlist
backend. Start with whole signals, then refine selected RTL bits as needed.
Hidden intermediate signals are followed automatically; visible endpoints become
interactive navigation choices.

## Run

Install dependencies with `python -m pip install -r requirements.txt`, then run:

```powershell
.\venv\Scripts\python.exe main.py --config data/input.json
```

The config selects RTL sources, the Yosys executable and output directory, the
synthesis top, and the initial signal and direction. CLI arguments override its
values. To reuse an existing netlist:

```powershell
.\venv\Scripts\python.exe main.py yosys=false --config data/input.json
```

At the navigation prompt, use a connection number to continue, `bits 3` or
`bits 3:0` to refine bits, `bits all` for all bits, `signal` for whole-signal
tracing, `forward` / `backward` to change direction, `b` to go back, `r` to
restore the root, and `q` to quit. Use `--view graph` for graph JSON output.

## References and verification

- [Backend architecture, tracing API and CLI](rtl_netlist/README.md)
- [Scripted graph tests and reports](testing_env/README.md)

Run the graph comparisons with:

```powershell
.\venv\Scripts\python.exe testing_env/scripts/run_graph_tests.py --all
```

The configured Yosys executable is required for cases that regenerate a netlist.
