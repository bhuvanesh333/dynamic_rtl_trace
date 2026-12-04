"""Shared wire names must not masquerade as hardware feedback paths."""
import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from rtl_netlist import NetlistJsonParser, TraceSelection
from testing_env.schematic.scripts.suite_policy import validate_alias_paths


class AliasPathTests(unittest.TestCase):
    def test_alias_cycles_removed_but_named_endpoints_and_cell_feedback_remain(self):
        module = {
            'attributes': {'top': '1'},
            'ports': {'start': {'direction': 'input', 'bits': [4]}},
            'netnames': {
                'start': {'hide_name': 0, 'bits': [4]},
                '$alias': {'hide_name': 1, 'bits': [4]},
                'copy': {'hide_name': 0, 'bits': [4]},
                'out': {'hide_name': 0, 'bits': [5]},
            },
            'cells': {
                name: {'type': '$not', 'port_directions': {'A': 'input', 'Y': 'output'},
                       'connections': {'A': [4], 'Y': [wire]}}
                for name, wire in [('feedback', 4), ('consumer', 5)]
            },
        }
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        netlist = Path(temporary.name) / 'netlist.json'
        netlist.write_text(json.dumps({'modules': {'top': module}}), encoding='utf-8')
        for mode in ('signal', 'bit'):
            for direction in ('forward', 'backward'):
                with self.subTest(mode=mode, direction=direction):
                    parser = NetlistJsonParser.from_file(netlist)
                    self.addCleanup(parser.close)
                    parser.build_module_hierarchy()
                    selection = TraceSelection('top.start', mode,
                                               frozenset({0}) if mode == 'bit' else frozenset())
                    graph = parser.start_trace(selection, direction)
                    paths = parser.trace(graph, selection, direction)
                    self.assertFalse(any(target == selection and all(e.kind == 'alias' for e in edges)
                                         for edges, target in paths))
                    self.assertTrue(any(target.signal_id == 'top.copy' and
                                        all(e.kind == 'alias' for e in edges)
                                        for edges, target in paths))
                    self.assertTrue(any(target == selection and
                                        any(e.through_cell == 'top:cell:feedback' for e in edges)
                                        for edges, target in paths))
                    if direction == 'forward':
                        self.assertTrue(any(target.signal_id == 'top.out' for _, target in paths))

    def test_harness_rejects_alias_cycle_but_accepts_cell_feedback(self):
        for mode in ('signal', 'bit'):
            with self.subTest(mode=mode):
                graph = {
                    'current': {'signal': 'top.start', 'mode': mode,
                                'bits': [0] if mode == 'bit' else []},
                    'paths': [{'edges': [
                        {'target': 'top.$alias', 'kind': 'alias', 'bit_pairs': [[0, 0]]},
                        {'target': 'top.start', 'kind': 'alias', 'bit_pairs': [[0, 0]]},
                    ]}],
                }
                with self.assertRaisesRegex(ValueError, 'Alias-only cycle'):
                    validate_alias_paths(graph)
                graph['paths'][0]['edges'][0]['kind'] = 'through_cell'
                validate_alias_paths(graph)


if __name__ == '__main__':
    unittest.main()
