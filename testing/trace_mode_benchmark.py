"""Measure topology discovery separately from first and cached bit refinement."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rtl_netlist.netlist_json_parser import NetlistJsonParser
from rtl_netlist.models import TraceSelection
from testing.ijson_memory_test import Measurement


def benchmark(path, instance, signal_name, direction, bit):
    report = {'input': str(path), 'instance': instance, 'signal': signal_name,
              'direction': direction, 'bit': bit, 'phases': {}}
    with Measurement() as sample:
        parser = NetlistJsonParser.from_file(path)
    report['phases']['module_store_open'] = sample.result()
    with parser:
        with Measurement() as sample:
            selection = TraceSelection(f'{instance}.{signal_name}')
            graph = parser.start_trace(selection, direction)
            paths = parser.explore_signal(graph, selection)
        result = sample.result()
        result.update(nodes=len(graph.nodes), edges=len(graph.edges),
                      bit_mappings=len(graph.bit_mappings), visible_paths=len(paths))
        report['phases']['signal_startup'] = result
        selected_bit = TraceSelection.for_range(graph.signal(graph.root_id), bit, bit)
        for label in ('first_bit_refinement', 'cached_bit_refinement'):
            with Measurement() as sample:
                paths = parser.trace_bits(graph, selected_bit)
            result = sample.result()
            result.update(nodes=len(graph.nodes), edges=len(graph.edges),
                          bit_mappings=len(graph.bit_mappings), visible_paths=len(paths))
            report['phases'][label] = result
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--instance', default='alu_unit')
    parser.add_argument('--signal', default='z')
    parser.add_argument('--direction', choices=('forward', 'backward'), default='backward')
    parser.add_argument('--bit', type=int, default=3)
    parser.add_argument('--report', type=Path, default=ROOT / 'logs/trace_modes_benchmark_report.json')
    args = parser.parse_args()
    report = benchmark(args.input.resolve(), args.instance, args.signal, args.direction, args.bit)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    print(f'Report: {args.report}')


if __name__ == '__main__':
    main()
