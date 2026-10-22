import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import sys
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
    pending_json = yosys_output_dir / "netlist.pending.json"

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

        include_dirs.update(file.parent.resolve() for file in sv_files)
        include_dirs.update(file.parent.resolve() for file in rtl_folder.rglob("*.svh"))

        lines = [
            "-D SYNTHESIS=1",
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
            f'read_slang --single-unit --no-proc --best-effort-hierarchy --error-limit 0 -f {sources.name}',
            "hierarchy -auto-top",
            "proc -noopt",
            "memory_collect",
            f'tee -o "{(yosys_output_dir / "gate_stats.txt").as_posix()}" stat',
            f'write_json "{pending_json.as_posix()}"'
        ]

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

        yosys_log = log_file.with_name(log_file.stem + ".yosys.log")
        logger.info("Running Yosys; full output: %s", yosys_log)
        print(f"Running Yosys. Output log: {yosys_log}", flush=True)
        import time

        a1 = time.perf_counter()
        # Send bytes directly to disk: PIPE/text capture duplicates large logs in RAM.
        pending_json.unlink(missing_ok=True)
        with yosys_log.open("wb") as output_file:
            result = subprocess.run(
                command,
                cwd=yosys_output_dir,
                env=yosys_env,
                stdout=output_file,
                stderr=subprocess.STDOUT,
            )

        with yosys_log.open(encoding="utf-8", errors="replace") as output_file:
            for line in output_file:
                if any(word in line.lower() for word in (
                    "warning:", "error:", "fatal:", "build failed", "std::bad_alloc"
                )):
                    log_yosys_output(line, "combined")
        if result.returncode != 0:
            logger.error("Yosys failed with exit code %s", result.returncode)
            raise RuntimeError(f"Yosys execution failed; see {yosys_log}")

        if not pending_json.is_file() or pending_json.stat().st_size == 0:
            raise RuntimeError(f"Yosys produced no netlist; see {yosys_log}")
        pending_json.replace(netlist_json)

        logger.info("Yosys completed successfully.")
        a2 = time.perf_counter()

        logger.info("Time taken to generate netlist.json: %.3f seconds", a2 - a1)
        print(f"Generated: {netlist_json} ({netlist_json.stat().st_size:,} bytes)", flush=True)
    else:
        logger.info("Yosys disabled; reusing: %s", netlist_json)



    # --------------------------------------------------
    # Step 4: netlist.json (netlist) parsing
    # --------------------------------------------------

    module = "top_earlgrey"
    signal_name = "mio_in_i"
    bit_range = None  # None: full signal; (n, n): single bit; (3, 0): range.
    direction = "forward"
    with NetlistJsonParser.from_file(netlist_json_path=netlist_json) as netlist_json:
        netlist_json.build_module_hierarchy()
        matches = netlist_json.find_modules(
            module_name=module,
            signal_name=signal_name,
            file_path=r"C:\Bhuvanesh\formal_tool\dynamic_rtl_trace\Design\Opentitan_rtl_and_csv\opentitan_build\src\lowrisc_systems_top_earlgrey_0.1\rtl\autogen\top_earlgrey.sv",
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
                                  direction=direction, bit_range=bit_range)

        step_by_step = False  # False: follow hidden signals to visible endpoints.
        current_state = (graph.root_id, graph.root_bits)
        history = []

        def label(signal_id, bits):
            signal = graph.model.signals[signal_id]
            if signal.constant_value is not None:
                return signal.name
            return signal_id + "[" + ",".join(map(str, sorted(bits))) + "]"

        while True:
            current_id, current_bits = current_state
            paths = netlist_json.connection_paths(
                graph, current_id, current_bits, direction, step_by_step)
            logger.info("Current signal: %s", label(current_id, current_bits))
            endpoints = []
            for number, (path, endpoint) in enumerate(paths, start=1):
                connection = label(path[0].source, {a for a, _ in path[0].bit_pairs})
                for edge in path:
                    mapping = ", ".join(f"{a}->{b}" for a, b in sorted(edge.bit_pairs))
                    connection += (f" -> [{edge.through_cell or 'constant'}; bits {mapping}] -> "
                                   + label(edge.target, {b for _, b in edge.bit_pairs}))
                logger.info("%d. %s", number, connection)
                endpoints.append(endpoint)
            if not paths:
                logger.info("End of this branch")
            choice = input("Choose connection, b to go back, r for root, q to stop: ").strip().lower()
            if choice == "q":
                break
            if choice == "r":
                current_state = (graph.root_id, graph.root_bits)
                history.clear()
                continue
            if choice == "b":
                if history:
                    current_state = history.pop()
                else:
                    logger.info("Already at root")
                continue
            if not choice.isdigit() or not 1 <= int(choice) <= len(endpoints):
                logger.info("Invalid selection")
                continue
            history.append(current_state)
            current_state = endpoints[int(choice) - 1]

if __name__ == "__main__":
    setup_logging()
    run_yosys = parse_arguments()
    try:
        main(run_yosys=run_yosys)
    except Exception as exc:
        logger.exception("Run failed")
        print(f"Run failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
