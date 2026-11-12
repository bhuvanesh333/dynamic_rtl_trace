"""Run independent RTL source and schematic workflows from a grouped config."""
import argparse
from pathlib import Path
import sys

from configuration import AppConfig
from generate_netlist import NetlistGenerator
from logger import logger, setup_logging
from rtl_sources import RtlSources
from rtl_trace import AstIndex, RtlSignalQuery, RtlTraceAst
from rtl_netlist import NetlistJsonParser, TraceSelection
from rtl_netlist.cli.navigator import navigate
from rtl_netlist.cli.traversal_metrics import TraversalMetrics


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="Grouped JSON config or graph test-case file; CLI overrides config")
    parser.add_argument("--rtl-workspace", type=Path)
    parser.add_argument("--top", help="Elaboration top for Slang and Yosys; omit for auto-detection")
    parser.add_argument("--output-dir", type=Path, help="Shared AST/netlist output directory")
    parser.add_argument("--yosys-executable", type=Path)
    parser.add_argument("--slang-executable", type=Path)
    for flag, description in {
        "ast": "Enable RTL AST loading/indexing/querying",
        "rerun-ast": "Regenerate AST instead of reusing JSON",
        "schematic": "Enable schematic generation/loading/navigation",
        "rerun-schematic": "Regenerate netlist instead of reusing JSON",
    }.items():
        parser.add_argument(f"--{flag}", action=argparse.BooleanOptionalAction,
                            default=None, help=description)
    parser.add_argument("--ast-file", type=Path)
    parser.add_argument("--module", help="Override module selection in both workflows")
    parser.add_argument("--signal-name", help="Override schematic signal selection")
    parser.add_argument("--direction", choices=("forward", "backward"), help="Override direction in both workflows")
    parser.add_argument("--source-file", type=Path)
    parser.add_argument("--source-line", type=int)
    parser.add_argument("--source-column", type=int)
    parser.add_argument("--view", choices=("paths", "graph"), help="Schematic display")
    parser.add_argument("--bit-range", help="Schematic RTL bit range HIGH:LOW or None")
    args = parser.parse_args(argv)
    try:
        config = AppConfig.from_file(args.config) if args.config else AppConfig()
        return config.apply_cli(args).validate()
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))


class TraceApplication:
    """Coordinate shared source preparation and independently configured workflows."""

    def __init__(self, config:AppConfig):
        self.config = config

    def run(self):
        config = self.config.validate()
        log_file = setup_logging()
        logger.info("Starting run; log: %s", log_file)
        needs_sources = ((config.rtl_trace.enabled and config.rtl_trace.rerun) or
                         (config.schematic.enabled and config.schematic.rerun))
        if (needs_sources or config.schematic.enabled) and not config.design.workspace.is_dir():
            raise FileNotFoundError(f"RTL workspace not found: {config.design.workspace}")

        # sources contains sources.f file path
        sources = (RtlSources(config.design.workspace, config.design.output_dir).prepare()
                   if needs_sources else None)
        
        if config.rtl_trace.enabled:
            self.run_rtl_trace(sources)
        if config.schematic.enabled:
            self.run_schematic(sources)

    def run_rtl_trace(self, sources):
        config, rtl = self.config, self.config.rtl_trace
        
        if rtl.rerun:
            ast_path = RtlTraceAst(
                config.design.workspace, config.design.output_dir, top=config.design.top,
                slang_executable=config.tools.slang, yosys_executable=config.tools.yosys,
            ).generate(sources)
        else:
            ast_path = rtl.ast_file or config.design.output_dir / "ast_source.json"
            if not ast_path.is_file():
                raise FileNotFoundError(f"AST file not found: {ast_path}; use --rerun-ast")
        with AstIndex.from_file(ast_path, rebuild=rtl.rerun) as ast:
            index = ast.build_semantic_index()
            summary = index.summary()
            logger.info("RTL semantic index: %s", summary)
            print(f"RTL index: {summary['instances']} instances, {summary['signals']} signals, "
                  f"{summary['assignments']} assignments, {summary['issues']} analysis issues", flush=True)
            select = rtl.select
            query = RtlSignalQuery(index, source_base_dir=ast_path.parent)
            print(f"Selected source: {select['file']}:{select['line']}:{select['column']}")
            count = 0
            for signal in query.source_matches(
                    select["file"], select["line"], column=select["column"],
                    module=select.get("module")):
                count += 1
                print(f"\nRTL source match {count}: {signal.instance_path}")
                query.print_report(signal, direction=rtl.direction, line=select["line"], column=select["column"])
            if not count:
                raise ValueError(f"No indexed signal at {select['file']}:{select['line']}:{select['column']}")

    def run_schematic(self, sources):
        config, settings = self.config, self.config.schematic
        rtl_folder = config.design.workspace
        netlist_json = config.design.output_dir / "netlist.json"
        if settings.rerun:
            netlist_json = NetlistGenerator(
                config.design.output_dir, config.tools.yosys, top=config.design.top,
            ).generate(sources)
        elif not netlist_json.is_file():
            raise FileNotFoundError(f"Netlist file not found: {netlist_json}; use --rerun-schematic")
        module, signal_name = settings.select["module"], settings.select["signal"]
        bit_range, direction, view = settings.select.get("bits"), settings.direction, settings.view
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


def main(config:AppConfig):
    TraceApplication(config).run()


if __name__ == "__main__":
    config = parse_arguments()
    try:
        main(config)
    except Exception as exc:
        logger.exception("Run failed")
        print(f"Run failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
