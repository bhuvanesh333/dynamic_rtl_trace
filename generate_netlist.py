"""Standalone Yosys netlist generation; independent of the tracing backend."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from logger import logger, log_yosys_output, setup_logging
from rtl_sources import RtlSources
from configuration import default_yosys_executable, validate_top
from tool_environment import tool_environment

class NetlistGenerator:
    """Create Yosys scripts and generate a netlist without importing tracing."""

    def __init__(self, output_dir, yosys_executable=None, *, top=None):
        if yosys_executable is None:
            yosys_executable = default_yosys_executable()
        self.top = validate_top(top)
        self.executable = Path(yosys_executable).resolve()
        self.output_dir = Path(output_dir).resolve()
        self.script_path = self.output_dir / "netlist.ys"
        self.netlist_path = self.output_dir / "netlist.json"

    def generate(self, sources_file) -> Path:
        """Generate from a file list; relative entries use output_dir as their base."""
        sources = Path(sources_file).resolve()
        if not sources.is_file():
            raise FileNotFoundError(f"Source list not found: {sources}")
        if not self.executable.is_file():
            raise FileNotFoundError(f"Yosys executable not found: {self.executable}")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        # This read_slang build treats quotes around -f paths literally.
        staged_sources = self.output_dir / "sources.f"
        if sources != staged_sources:
            shutil.copyfile(sources, staged_sources)
        self.write_script()
        self.run_yosys()
        return self.netlist_path

    def write_script(self):
        lines = [
            'read_slang --single-unit --no-proc --best-effort-hierarchy --error-limit 0 '
            + (f'--top {self.top} ' if self.top else '') + '-f sources.f',
            f'hierarchy -top {self.top}' if self.top else 'hierarchy -auto-top',
            "proc -noopt",
            "memory_collect",
            # "opt_clean",  # Remove unused cells and wires
            f'tee -o "{(self.output_dir / "gate_stats.txt").as_posix()}" stat',
            f'write_json "{self.netlist_path.as_posix()}"'
        ]

        with open(self.script_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info("Created: %s", self.script_path)

    def run_yosys(self):
        command = [
            str(self.executable),
            "-s",
            str(self.script_path)
        ]

        yosys_env = tool_environment(self.executable)

        log_file = setup_logging()
        yosys_log = log_file.with_name(log_file.stem + ".yosys.log")
        logger.info("Running Yosys; full output: %s", yosys_log)
        print(f"Running Yosys. Output log: {yosys_log}", flush=True)

        # Send bytes directly to disk: PIPE/text capture duplicates large logs in RAM.
        with yosys_log.open("wb") as output_file:
            result = subprocess.run(
                command,
                cwd=self.output_dir,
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

        if not self.netlist_path.is_file() or self.netlist_path.stat().st_size == 0:
            raise RuntimeError(f"Yosys produced no netlist; see {yosys_log}")

        logger.info("Yosys completed successfully.")
        print(f"Generated: {self.netlist_path} ({self.netlist_path.stat().st_size:,} bytes)", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top", help="Synthesis top; omit for auto-detection")
    parser.add_argument("--rtl-workspace", required=True, type=Path)
    parser.add_argument("--output-dir", type=Path,
                        help="Default: RTL workspace parent / yosys_file")
    parser.add_argument("--yosys-executable", type=Path,
                        help="Default: data/input.json tools.yosys")
    args = parser.parse_args(argv)
    output_dir = (args.output_dir if args.output_dir is not None
                  else args.rtl_workspace.resolve().parent / "yosys_file")
    try:
        sources = RtlSources(args.rtl_workspace, output_dir).prepare()
        NetlistGenerator(output_dir, args.yosys_executable, top=args.top).generate(sources)
    except Exception as exc:
        logger.exception("Netlist generation failed")
        print(f"Netlist generation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
