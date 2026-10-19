import os
import json
from pathlib import Path
import shutil
import subprocess


netlist_path = Path("C:/Bhuvanesh/formal_tool/dynamic_rtl_trace/Design/adder_4bit/yosys_file/netlist.json")
yosys_exe = Path("C:/Users/Bhuvanesh/Downloads/oss-cad-suite-windows-x64-20260904/oss-cad-suite-windows-x64-20260904/oss-cad-suite/bin/yosys.exe")
output_dir = Path(__file__).resolve().parent / "cell_gate_output"
# Select one cell from the original JSON, using its exact parent module name.
module_name = "alu_unit"
cell_name = "$0"


def render_graphviz(dot_path):
    """Render a Graphviz DOT file to an SVG beside the source file."""
    dot_path = Path(dot_path)
    project_dir = Path(__file__).resolve().parents[1]
    dot = shutil.which("dot")
    if not dot:
        dot = next((project_dir / "testing/tools/graphviz").rglob("dot.exe"), None)
    if not dot:
        print("Graphviz dot not found; render gate_level.dot after installing Graphviz.")
        return None
    svg_path = dot_path.with_suffix(".svg")
    subprocess.run([str(dot), "-Tsvg", str(dot_path), "-o", str(svg_path)], check=True)
    print(f"SVG: {svg_path}")
    return svg_path


def extract_cell():
    """Wrap the selected cell with input/output ports for isolated synthesis."""
    netlist = json.loads(netlist_path.read_text(encoding="utf-8"))
    modules = netlist["modules"]
    if module_name not in modules:
        raise ValueError(f"Module not found: {module_name}. Available: {list(modules)}")
    cells = modules[module_name].get("cells", {})
    if cell_name not in cells:
        raise ValueError(f"Cell not found: {cell_name}. Available: {list(cells)}")
    cell = cells[cell_name]
    directions = cell.get("port_directions")
    if not directions and cell["type"] in modules:
        directions = {name: port["direction"]
                      for name, port in modules[cell["type"]]["ports"].items()}
    if not directions:
        raise ValueError("Selected cell has no port direction information")
    # Expose only this cell's pins as wrapper ports. Retain parameters and any
    # referenced module definitions so parameterized operators/submodules work.
    ports = {name: {"direction": directions[name], "bits": bits}
             for name, bits in cell["connections"].items()}
    top = "selected_cell_gate_view"
    while top in modules:
        top += "_"
    for module in modules.values():
        module.get("attributes", {}).pop("top", None)
    modules[top] = {
        "attributes": {"top": "1"},
        "ports": ports,
        "cells": {"selected_cell": cell},
        "netnames": {name: {"hide_name": 0, "bits": port["bits"], "attributes": {}}
                     for name, port in ports.items()},
    }
    isolated_path = output_dir / "selected_cell.json"
    isolated_path.write_text(json.dumps(netlist, indent=2), encoding="utf-8")
    print(f"Selected cell: {module_name}/{cell_name} ({cell['type']})", flush=True)
    return isolated_path, top


def create_yosys_script(isolated_path, top):
    """Write the commands that generate gate-level JSON and DOT."""
    script_path = output_dir / "gate_level.ys"

    commands = [
        f'read_json "{isolated_path.as_posix()}"',
        f"synth -top {top} -flatten",
        "check",
        'tee -o "gate_statss.txt" stat',
        'write_json "gate_level.json"',
        # DOT schematic can be opened/rendered using Graphviz.
        'show -format dot -prefix gate_level',
    ]

    script_path.write_text("\n".join(commands) + "\n", encoding="utf-8")
    return script_path


def run_yosys(script_path):
    """Run Yosys with its OSS CAD Suite DLL environment."""
    project_dir = Path(__file__).resolve().parents[1]
    executable = yosys_exe if yosys_exe.is_absolute() else project_dir / yosys_exe
    if not executable.is_file():
        raise FileNotFoundError(f"Yosys executable not found: {executable}")

    suite_dir = executable.parent.parent
    env = os.environ.copy()
    env["YOSYSHQ_ROOT"] = str(suite_dir) + os.sep
    env["PATH"] = os.pathsep.join([
        str(suite_dir / "bin"), str(suite_dir / "lib"), env.get("PATH", ""),
    ])

    print("Running Yosys...", flush=True)
    # Inherit stdout/stderr so Yosys progress appears directly in the terminal.
    subprocess.run([str(executable), "-s", str(script_path)],
                   cwd=output_dir, env=env, check=True)


def main():
    output_dir.mkdir(parents=True, exist_ok=True)
    isolated_path, top = extract_cell()
    script_path = create_yosys_script(isolated_path, top)
    run_yosys(script_path)
    render_graphviz(output_dir / "gate_level.dot")
    print(f"Gate-level JSON and schematic: {output_dir}")


if __name__ == "__main__":
    main()
