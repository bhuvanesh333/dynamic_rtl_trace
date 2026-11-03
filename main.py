import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from logger import logger, log_yosys_output, setup_logging
from rtl_netlist import NetlistJsonParser
from rtl_netlist.cli.traversal_metrics import TraversalMetrics
from rtl_netlist import TraceSelection
from rtl_netlist.cli.navigator import navigate

INPUT_JSON = Path(__file__).resolve().parent / "data" / "input.json"

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Generate a Yosys netlist and parse it."
    )

    parser.add_argument(
        "yosys",
        nargs="?",
        default=None,
        choices=("yosys=true", "yosys=false"),
        help=(
            "yosys=true runs Yosys (default); yosys=false reuses the existing "
            "netlist.json"
        )
        )

    parser.add_argument("--config", type=Path, help="JSON config or test-case file (arguments only); CLI arguments override JSON values. Relative paths use the current working directory.")
    parser.add_argument("--rtl-workspace", type=Path)
    parser.add_argument("--yosys-output", type=Path,
                        help="Output directory (default: RTL workspace parent / yosys_file)")
    parser.add_argument("--yosys-executable", type=Path,
                        help="Yosys executable (default: data/input.json yosys.executable)")
    parser.add_argument("--module")
    parser.add_argument("--top", help="Synthesis top module; defaults to frontend auto-detection")
    parser.add_argument("--view", choices=("paths", "graph"), help="Display paths (default) or graph JSON")
    parser.add_argument("--signal-name")
    parser.add_argument("--bit-range", help="HIGH:LOW or None (default: None)")
    parser.add_argument("--direction", choices=("forward", "backward"))
    args = parser.parse_args()
    if args.config is not None:
        try:
            with args.config.open(encoding="utf-8") as file:
                config = json.load(file)
            if not isinstance(config, dict):
                raise ValueError("Config must be a JSON object")
            if "arguments" in config:
                arguments = config["arguments"]
                if not isinstance(arguments, dict):
                    raise ValueError("arguments must be a JSON object")
                config = {
                    **arguments,
                    "rtl": {"workspace": arguments.get("rtl_workspace")},
                    "yosys": {
                        "enabled": arguments.get("yosys", True),
                        "output": arguments.get("yosys_output"),
                        "executable": arguments.get("yosys_executable"),
                        "top": arguments.get("top"),
                    },
                }
            rtl = config.get("rtl", {})
            yosys = config.get("yosys", {})
            if not isinstance(rtl, dict) or not isinstance(yosys, dict):
                raise ValueError("rtl and yosys must be JSON objects")
            defaults = {
                "rtl_workspace": rtl.get("workspace"),
                "yosys_output": yosys.get("output"),
                "yosys_executable": yosys.get("executable"),
                "module": config.get("module"),
                "top": yosys.get("top"),
                "signal_name": config.get("signal_name"),
                "bit_range": config.get("bit_range"),
                "direction": config.get("direction"),
                "view": config.get("view"),
            }
            for name, value in defaults.items():
                if getattr(args, name) is None:
                    setattr(args, name, value)
            if args.yosys is None:
                enabled = yosys.get("enabled", True)
                if not isinstance(enabled, bool):
                    raise ValueError("yosys.enabled must be true or false")
                args.yosys = "yosys=true" if enabled else "yosys=false"
        except (OSError, ValueError) as exc:
            parser.error(f"Cannot load config: {exc}")
    if args.top is not None and (not isinstance(args.top, str) or
                                 not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_$]*", args.top)):
        parser.error("--top must be a simple SystemVerilog module identifier")
    args.yosys = args.yosys or "yosys=true"
    args.view = args.view or "paths"
    if args.view not in ("paths", "graph"):
        parser.error("view must be paths or graph")
    for name in ("rtl_workspace", "module", "signal_name", "direction"):
        if not isinstance(getattr(args, name), (str, Path)) or not str(getattr(args, name)).strip():
            parser.error(f"Provide --{name.replace('_', '-')} or its value in --config")
    if args.direction not in ("forward", "backward"):
        parser.error("direction must be forward or backward")
    for name in ("rtl_workspace", "yosys_output", "yosys_executable"):
        value = getattr(args, name)
        if value is not None:
            if not isinstance(value, (str, Path)) or not str(value).strip():
                parser.error(f"{name} must be a nonempty path")
            setattr(args, name, Path(value))
    if args.bit_range is None or str(args.bit_range).lower() == "none":
        args.bit_range = None
    else:
        try:
            high, low = str(args.bit_range).split(":")
            args.bit_range = (int(high), int(low))
            if args.bit_range[0] < args.bit_range[1]:
                raise ValueError("HIGH must be >= LOW")
        except ValueError:
            parser.error("--bit-range must be HIGH:LOW or None")
    return args



def main(*, run_yosys, rtl_workspace, yosys_output=None, yosys_executable=None,
         module, signal_name, bit_range, direction, view="paths", top=None):
    log_file = setup_logging()
    logger.info("Starting run (yosys=%s); log: %s", run_yosys, log_file)
    rtl_folder = Path(rtl_workspace).resolve()
    yosys_output_dir = (Path(yosys_output).resolve() if yosys_output is not None
                        else rtl_folder.parent / "yosys_file")
    yosys_exe_path = None
    if run_yosys:
        if yosys_executable is None:
            with open(INPUT_JSON, "r") as input_file:
                yosys_executable = json.load(input_file)["yosys"]["executable"]
        yosys_exe_path = Path(yosys_executable).resolve()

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

        include_dirs.update(file.parent.resolve() for file in sv_files)
        include_dirs.update(file.parent.resolve() for file in rtl_folder.rglob("*.svh"))
        include_dirs.update(
            folder.resolve()
            for folder in rtl_folder.rglob("include")
            if folder.is_dir()
        )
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
            f'read_slang --single-unit --no-proc --best-effort-hierarchy --error-limit 0 '
            f'{"--top " + top + " " if top else ""}-f {sources.name}',
            f'hierarchy -top {top}' if top else 'hierarchy -auto-top',
            "proc -noopt",
            "memory_collect",
            "opt_clean",  # Remove unused cells and wires
            f'tee -o "{(yosys_output_dir / "gate_stats.txt").as_posix()}" stat',
            f'write_json "{netlist_json.as_posix()}"'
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

        if not netlist_json.is_file() or netlist_json.stat().st_size == 0:
            raise RuntimeError(f"Yosys produced no netlist; see {yosys_log}")

        logger.info("Yosys completed successfully.")
        a2 = time.perf_counter()

        logger.info("Time taken to generate netlist.json: %.3f seconds", a2 - a1)
        print(f"Generated: {netlist_json} ({netlist_json.stat().st_size:,} bytes)", flush=True)
    else:
        logger.info("Yosys disabled; reusing: %s", netlist_json)



    # --------------------------------------------------
    # Step 4: netlist.json (netlist) parsing
    # --------------------------------------------------

    with NetlistJsonParser.from_file(
        netlist_json_path=netlist_json, source_base_dir=rtl_folder,
    ) as netlist_json:
        hierarchy = netlist_json.build_module_hierarchy()
        instances = ([module] if module in hierarchy.instances else
                     hierarchy.instances_by_rtl_name.get(module, []))
        matches = []
        for instance_path in instances:
            instance = hierarchy.instances[instance_path]
            data = netlist_json.modules[instance.module_type]
            if signal_name in data.get("netnames", {}) or signal_name in data.get("ports", {}):
                matches.append({"instance_path": instance_path, "module": instance.module_type,
                                "file_path": instance.source_file, "line": instance.source_line})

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

        root_signal = netlist_json.search_signal(selected_instance, signal_name)
        selection = (TraceSelection(root_signal.id) if bit_range is None else
                     TraceSelection.for_range(root_signal, *bit_range))
        initial_metrics = TraversalMetrics()
        with initial_metrics:
            graph = netlist_json.start_trace(selection, direction, observer=initial_metrics)

        navigate(netlist_json, graph, direction, initial_metrics=initial_metrics, view=view)

if __name__ == "__main__":
    setup_logging()
    args = parse_arguments()
    try:
        main(run_yosys=args.yosys == "yosys=true", rtl_workspace=args.rtl_workspace,
             yosys_output=args.yosys_output, module=args.module, signal_name=args.signal_name,
             bit_range=args.bit_range, direction=args.direction,
             yosys_executable=args.yosys_executable, view=args.view, top=args.top)
    except Exception as exc:
        logger.exception("Run failed")
        print(f"Run failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
