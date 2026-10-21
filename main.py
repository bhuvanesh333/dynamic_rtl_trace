import argparse
import json
import os
import re
from pathlib import Path
import subprocess
from logger import logger, log_yosys_output, setup_logging
from rtl_netlist.netlist_json_parser import NetlistJsonParser

INPUT_JSON = Path(__file__).resolve().parent / "data" / "input.json"

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Generate a Yosys netlist and parse it."
    )

    parser.add_argument(
        "yosys",
        nargs="?",
        default="yosys=true",
        choices=("yosys=true", "yosys=false"),
        help=(
            "yosys=true runs Yosys (default); yosys=false reuses the existing "
            "netlist.json"
        )
        )

    args = parser.parse_args()
    return args.yosys == "yosys=true"


def main(run_yosys=True):
    log_file = setup_logging()
    logger.info("Starting run (yosys=%s); log: %s", run_yosys, log_file)
    with open(INPUT_JSON, "r") as input_file:
        input_json_data = json.load(input_file)

    rtl_folder = Path(input_json_data["rtl"]["workspace"])
    yosys_exe_path = Path(input_json_data["yosys"]["executable"])
    yosys_output_dir = Path(input_json_data["yosys"]["output"])

    sources = yosys_output_dir / "sources.f"
    netlist_ys = yosys_output_dir / "netlist.ys"
    netlist_json = yosys_output_dir / "netlist.json"

    # Check paths
    if not rtl_folder.exists():
        raise FileNotFoundError(f"RTL folder not found: {rtl_folder}")

    if run_yosys and not yosys_exe_path.exists():
        raise FileNotFoundError(f"Yosys executable not found: {yosys_exe_path}")

    if run_yosys:

        yosys_output_dir.mkdir(parents=True, exist_ok=True)

        # Find all SystemVerilog files
        sv_files = list(rtl_folder.rglob("*.sv"))

        if not sv_files:
            raise RuntimeError("No .sv files found")

        included_files = set()
        for sv_file in sv_files:
            source_text = sv_file.read_text(encoding="utf-8", errors="strict")
            for include_name in re.findall(r'^\s*`include\s+"([^"]+)"', source_text, re.MULTILINE):
                included_path = (sv_file.parent / include_name).resolve()
                if included_path.exists():
                    included_files.add(included_path)

        root_sv_files = [
            sv_file for sv_file in sv_files
            if sv_file.resolve() not in included_files
        ]

    # --------------------------------------------------
    # Step 1: Create sources.f
    # --------------------------------------------------
        include_dirs = {rtl_folder.resolve()}

        for pattern in ("*.sv", "*.svh"):
            include_dirs.update(
                file.parent.resolve()
                for file in rtl_folder.rglob(pattern)
            )

        lines = [
            *[
                f'-I "{folder.as_posix()}"'
                for folder in sorted(include_dirs)
            ],
            *[
                f'"{sv_file.as_posix()}"'
                for sv_file in root_sv_files
            ],
        ]

        with open(sources, "w") as f:
            f.write("\n".join(lines))

        logger.info("Created: %s", sources)


    # --------------------------------------------------
    # Step 2: Create netlist.ys
    # --------------------------------------------------

        lines = [
            f'read_slang --single-unit --no-proc --best-effort-hierarchy --error-limit 0 -f {sources.as_posix()}',
            "hierarchy -auto-top",
            'tee -o "gate_stats.txt" stat',
            "proc -noopt",
            "memory_map",
            f'write_json {netlist_json.as_posix()}'
        ]

        # target_module = "alu_unit"       # Submodule
        # # target_module = "alu_unit" # Top module

        # lines = [
        #     f'read_slang --single-unit --no-proc --top {target_module} --error-limit 0 -f {sources.as_posix()}',
        #     f"hierarchy -top {target_module}",
        #     f"select -module {target_module}",
        #     f"write_json -selected {netlist_json.as_posix()}"
        # ]


        # target_module = "abc"

        # lines = [
        #     f'read_slang --single-unit --no-proc --best-effort-hierarchy --top {target_module} --error-limit 0 -f {sources.as_posix()}',
        #     f"hierarchy -top {target_module}",
        #     "proc -noopt",
        #     "memory_map",
        #     f"select -module {target_module}",
        #     f"write_json -selected {netlist_json.as_posix()}"
        # ]


        with open(netlist_ys, "w") as f:
            f.write("\n".join(lines))

        logger.info("Created: %s", netlist_ys)


    # --------------------------------------------------
    # Step 3: Run Yosys
    # --------------------------------------------------

        command = [
            str(yosys_exe_path),
            "-s",
            str(netlist_ys)
        ]

    # OSS CAD Suite executables depend on DLLs shipped in both bin and lib.
    # Supplying that environment here makes the script work without requiring
    # the caller to run environment.bat first.
        yosys_root = yosys_exe_path.parent.parent
        yosys_env = os.environ.copy()
        yosys_env["YOSYSHQ_ROOT"] = str(yosys_root) + os.sep
        yosys_env["PATH"] = os.pathsep.join([
            str(yosys_root / "bin"),
            str(yosys_root / "lib"),
            yosys_env.get("PATH", ""),
        ])

        logger.info("Running Yosys...")
        import time

        a1 = time.perf_counter()
        result = subprocess.run(
            command,
            cwd=rtl_folder,
            env=yosys_env,
            capture_output=True,
            text=True
        )

        log_yosys_output(result.stdout, "stdout")
        log_yosys_output(result.stderr, "stderr")
        if result.returncode != 0:
            logger.error("Yosys failed with exit code %s", result.returncode)
            raise RuntimeError("Yosys execution failed")

        logger.info("Yosys completed successfully.")
        a2 = time.perf_counter()

        logger.info("Time taken to parse netlist.json: %.3f seconds", a2 - a1)
    else:
        logger.info("Yosys disabled; reusing: %s", netlist_json)



    # --------------------------------------------------
    # Step 4: netlist.json (netlist) parsing
    # --------------------------------------------------

    module = "abc"
    signal_name = "z1"
    bit_index = 0  # RTL bit index; None traces the whole signal.
    bit_range = None  # Example: (3, 0); set bit_index=None to select a range.
    direction = "backward"
    with NetlistJsonParser.from_file(netlist_json_path=netlist_json) as netlist_json:
        netlist_json.build_module_hierarchy()
        matches = netlist_json.find_modules(
            module_name=module,
            signal_name=signal_name,
            file_path="C:/Bhuvanesh/formal_tool/dynamic_rtl_trace/Design/adder_4bit/rtl/adder4bit.sv",
        )

        if not matches:
            raise ValueError(f"No matching module and signal found: {module}.{signal_name}")

        for index, match in enumerate(matches, start=1):
            print(f"{index}. {match['instance_path']} ({match['module']}) | {match['file_path']}:{match['line']}")

        if len(matches) == 1:
            selected_instance = matches[0]["instance_path"]
        else:
            while True:
                choice = input(f"Choose module (1-{len(matches)}): ").strip()
                if choice.isdigit() and 1 <= int(choice) <= len(matches):
                    selected_instance = matches[int(choice) - 1]["instance_path"]
                    break
                print("Invalid selection")

        graph = netlist_json.start(instance_name=selected_instance, signal_name=signal_name,
                                  direction=direction, bit_index=bit_index, bit_range=bit_range)

        step_by_step = False  # False: follow hidden signals to visible endpoints.
        current_signal_id = graph.root_id
        history = []

        def get_edge_order(edge):
            return edge.target, edge.through_cell or ""

        def get_connection_paths(source_id):
            paths = []

            def follow_signal(signal_id, path, visited):
                signal = graph.model.signals[signal_id]

                # Already expanded signals reuse their stored connections.
                netlist_json.expand_signal(
                    instance_name=signal.hierarchy,
                    signal_name=signal.name,
                    bfs=graph,
                    direction=direction,
                    signal_id=signal_id,
                )

                connections = []
                for edge in graph.edges:
                    if edge.source == signal_id:
                        connections.append(edge)
                connections.sort(key=get_edge_order)

                # Keep a path even when a hidden signal has no next connection.
                if not connections:
                    if path:
                        paths.append(path)
                    return

                for edge in connections:
                    next_path = path + [edge]
                    next_signal = graph.model.signals[edge.target]

                    if step_by_step:
                        paths.append(next_path)
                    elif not next_signal.hidden:
                        paths.append(next_path)
                    elif edge.target in visited:
                        # Stop when this path comes back to a visited signal.
                        paths.append(next_path)
                    else:
                        # Follow hidden signals until a visible signal is reached.
                        next_visited = visited + [edge.target]
                        follow_signal(edge.target, next_path, next_visited)

            follow_signal(source_id, [], [source_id])
            return paths

        while True:
            paths = get_connection_paths(current_signal_id)
            logger.info("Current signal: %s", current_signal_id)

            # Display each path and remember its endpoint for user selection.
            endpoints = []
            option_number = 1

            for path in paths:
                connection = path[0].source
                for edge in path:
                    connection += f" -> [{edge.through_cell}] -> {edge.target}"

                logger.info("%d. %s", option_number, connection)
                last_edge = path[-1]
                endpoints.append(last_edge.target)
                option_number += 1

            if not paths:
                logger.info("End of this branch")

            choice = input(
                "Choose connection, b to go back, q to stop: "
            ).strip().lower()

            if choice == "q":
                break

            if choice == "b":
                if history:
                    current_signal_id = history.pop()
                else:
                    logger.info("Already at root")
                continue

            if not choice.isdigit():
                logger.info("Invalid selection")
                continue

            selected_number = int(choice)
            if selected_number < 1 or selected_number > len(endpoints):
                logger.info("Invalid selection")
                continue

            history.append(current_signal_id)
            selected_index = selected_number - 1
            current_signal_id = endpoints[selected_index]

if __name__ == "__main__":
    setup_logging()
    run_yosys = parse_arguments()
    try:
        main(run_yosys=run_yosys)
    except Exception:
        logger.exception("Run failed")
        raise SystemExit(1)
