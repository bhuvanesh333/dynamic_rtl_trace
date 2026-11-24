"""Run RTL and schematic workflows, with optional bidirectional source navigation."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import sys

from configuration import AppConfig
from generate_netlist import NetlistGenerator
from logger import logger, setup_logging
from rtl_sources import RtlSources
from rtl_trace import AstIndex, RtlSignalQuery, RtlTraceAst
from rtl_netlist import NetlistJsonParser, TraceSelection
from rtl_netlist.cli.navigator import navigate
from cross_probe import CrossProbeResolver
from cross_probe.cli import choose_target


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    shared = parser.add_argument_group("Shared design and trace options")
    shared.add_argument("--config", type=Path, help="Grouped JSON config or graph test-case file; CLI overrides config")
    shared.add_argument("--rtl-workspace", type=Path)
    shared.add_argument("--top", help="Elaboration top for Slang and Yosys; omit for auto-detection")
    shared.add_argument("--output-dir", type=Path, help="Shared AST/netlist output directory")
    shared.add_argument("--yosys-executable", type=Path)
    shared.add_argument("--slang-executable", type=Path)
    shared.add_argument("--module", help="Schematic module selection and RTL/cross-probe module filter")
    shared.add_argument("--direction", choices=("forward", "backward"), help="Override direction in both workflows")

    schematic = parser.add_argument_group(
        "Schematic tracing", "Use --no-ast --schematic --no-schematic-from-rtl for schematic-only tracing.")
    schematic.add_argument("--schematic", action=argparse.BooleanOptionalAction, default=None,
                           help="Enable schematic generation/loading/navigation")
    schematic.add_argument("--rerun-schematic", action=argparse.BooleanOptionalAction, default=None,
                           help="Regenerate netlist instead of reusing JSON")
    schematic.add_argument("--signal-name", help="Starting schematic signal for manual name-based selection")
    schematic.add_argument("--bit-range", help="Schematic RTL bit range HIGH:LOW or None; also applies to cross-probing")

    rtl = parser.add_argument_group(
        "RTL code tracing", "Use --ast --no-schematic for RTL-only tracing. AST options also support cross-probing.")
    rtl.add_argument("--ast", action=argparse.BooleanOptionalAction, default=None,
                     help="Enable the separate RTL dependency report")
    rtl.add_argument("--rerun-ast", action=argparse.BooleanOptionalAction, default=None,
                     help="Regenerate AST instead of reusing JSON")
    rtl.add_argument("--ast-file", type=Path, help="Existing AST JSON; requires --no-rerun-ast")

    source = parser.add_argument_group(
        "RTL source selection (RTL tracing and cross-probe)",
        "File, line and column are required for either workflow; instance and scope are optional filters.")
    source.add_argument("--source-file", type=Path)
    source.add_argument("--source-line", type=int)
    source.add_argument("--source-column", type=int)
    source.add_argument("--source-instance", help="Exact elaborated RTL instance for a repeated source definition")
    source.add_argument("--source-scope", help="Exact RTL declaration scope, including generated blocks")

    cross_probe = parser.add_argument_group(
        "Cross-probe", "Use --no-ast --schematic-from-rtl to start schematic tracing from RTL without the separate RTL report.")
    cross_probe.add_argument("--schematic-from-rtl", action=argparse.BooleanOptionalAction, default=None,
                             help="Start the schematic at the RTL source selection; needs AST and netlist JSON")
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
        
        needs_ast = config.rtl_trace.enabled or (config.schematic.enabled and config.schematic.from_rtl)
        regenerate_ast = needs_ast and config.rtl_trace.rerun
        regenerate_netlist = config.schematic.enabled and config.schematic.rerun
        needs_sources = regenerate_ast or regenerate_netlist

        if (needs_sources or config.schematic.enabled) and not config.design.workspace.is_dir():
            raise FileNotFoundError(f"RTL workspace not found: {config.design.workspace}")

        # sources contains sources.f file path
        sources = (RtlSources(config.design.workspace, config.design.output_dir).prepare()
                   if needs_sources else None)
        
        with ExitStack() as stack:
            query_factory = self._query_loader(stack, sources)
            if config.rtl_trace.enabled:
                self.run_rtl_trace(sources, query=query_factory(required=True))
            if config.schematic.enabled:
                self.run_schematic(sources, query_factory=query_factory)

    def _query_loader(self, stack, sources):
        query = None

        def load(*, required=False):
            nonlocal query
            if query is not None:
                return query
            config, rtl = self.config, self.config.rtl_trace
            ast_path = rtl.ast_file or config.design.output_dir / "ast_source.json"
            if not required and not ast_path.is_file():
                return None
            if rtl.rerun:
                if rtl.ast_file is not None:
                    raise ValueError('rtl_trace.ast_file loads an existing AST; remove it to regenerate')
                ast_path = RtlTraceAst(
                    config.design.workspace, config.design.output_dir, top=config.design.top,
                    slang_executable=config.tools.slang, yosys_executable=config.tools.yosys,
                ).generate(sources)
            if not ast_path.is_file():
                raise FileNotFoundError(f"AST file not found: {ast_path}; use --rerun-ast")
            ast = stack.enter_context(AstIndex.from_file(ast_path))
            query = RtlSignalQuery(ast.build_semantic_index(), source_base_dir=ast_path.parent)
            return query
        return load

    def run_rtl_trace(self, sources, *, query=None):
        if query is None:
            with ExitStack() as stack:
                return self.run_rtl_trace(sources, query=self._query_loader(stack, sources)(required=True))
        rtl = self.config.rtl_trace
        summary = query.index.summary()
        logger.info("RTL semantic index: %s", summary)
        print(f"RTL index: {summary['instances']} instances, {summary['signals']} signals, "
              f"{summary['assignments']} assignments, {summary['issues']} analysis issues", flush=True)
        select = rtl.select
        print(f"Selected source: {select['file']}:{select['line']}:{select['column']}")
        filters = {key: select.get(key) for key in ('module', 'instance', 'scope')}
        if self.config.schematic.from_rtl and self.config.schematic.enabled:
            signals = (match.signal for match in query.source_selections(
                select['file'], select['line'], column=select['column'], **filters))
        else:
            signals = query.source_matches(select['file'], select['line'], column=select['column'], **filters)
        count, seen = 0, set()
        for signal in signals:
            if signal.id in seen:
                continue
            seen.add(signal.id)
            count += 1
            print(f"\nRTL source match {count}: {signal.instance_path}")
            query.print_report(signal, direction=rtl.direction, line=select['line'], column=select['column'])
        if not count:
            raise ValueError(f"No indexed signal at {select['file']}:{select['line']}:{select['column']}")

    def run_schematic(self, sources, *, query_factory=None):
        if query_factory is None:
            with ExitStack() as stack:
                return self.run_schematic(sources, query_factory=self._query_loader(stack, sources))
        config, settings = self.config, self.config.schematic
        rtl_folder = config.design.workspace
        netlist_path = config.design.output_dir / "netlist.json"
        if settings.rerun:
            netlist_path = NetlistGenerator(
                config.design.output_dir, config.tools.yosys, top=config.design.top,
            ).generate(sources)
        elif not netlist_path.is_file():
            raise FileNotFoundError(f"Netlist file not found: {netlist_path}; use --rerun-schematic")
        bit_range, direction = settings.select.get("bits"), settings.direction
        with NetlistJsonParser.from_file(
            netlist_json_path=netlist_path, source_base_dir=rtl_folder,
            yosys_executable=config.tools.yosys,
        ) as netlist_json:
            hierarchy = netlist_json.build_module_hierarchy()
            resolver = CrossProbeResolver(netlist_json, query_factory=query_factory,
                                          netlist_base_dir=netlist_path.parent)
            if settings.from_rtl:
                select = config.rtl_trace.select
                choices = resolver.from_source(select['file'], select['line'], select['column'], bits=bit_range,
                                               **{key: select.get(key) for key in ('module', 'instance', 'scope')})
                selection = choose_target(choices)
                graph = netlist_json.start_trace(selection, direction)
                navigate(netlist_json, graph, direction, source_resolver=resolver)
                return
            module, signal_name = settings.select["module"], settings.select["signal"]
            instances = ([module] if module in hierarchy.instances else
                         hierarchy.instances_by_rtl_module_name.get(module, []))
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
            graph = netlist_json.start_trace(selection, direction)
            navigate(netlist_json, graph, direction, source_resolver=resolver)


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
