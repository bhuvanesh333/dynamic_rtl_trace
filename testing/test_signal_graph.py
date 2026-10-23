import unittest
from unittest.mock import patch
from rtl_netlist import TraceSelection
from rtl_netlist import NetlistJsonParser


def cell(kind, **pins):
    return {'type': kind,
            'port_directions': {pin: 'output' if pin in {'Y', 'Q'} else 'input' for pin in pins},
            'connections': pins}


def parser_for(netnames, cells):
    return NetlistJsonParser({'modules': {'top': {'netnames': netnames, 'cells': cells}}})


def mappings(graph, source, target):
    return set().union(*(pairs for e, pairs in graph.bit_mappings.items() if e.source == source and e.target == target))


class SignalGraphTest(unittest.TestCase):
    def example(self):
        return parser_for(
            {'z': {'bits': ['0', '0', 20, 21]}, 'a': {'bits': [10]},
             'b': {'bits': [11], 'offset': 1}, 'c': {'bits': [12], 'offset': 2}},
            {'and': cell('$and', A=[10], B=[11], Y=[20]),
             'or': cell('$or', A=[10], B=[12], Y=[21])})

    def test_single_root_shared_node_and_cell_specific_edges(self):
        parser = self.example()
        graph = parser.start('top', 'z', 'backward', (3, 2))
        self.assertEqual(graph.root_id, 'top.z')
        self.assertEqual(graph.root_bits, {2, 3})
        self.assertEqual(set(graph.model.signals), {'top.z', 'top.a', 'top.b', 'top.c'})
        self.assertEqual(len(graph.edges), 4)
        self.assertEqual(mappings(graph, 'top.z', 'top.a'), {(2, 0), (3, 0)})
        self.assertEqual(mappings(graph, 'top.z', 'top.b'), {(2, 1)})
        self.assertEqual(mappings(graph, 'top.z', 'top.c'), {(3, 2)})
        self.assertEqual(graph.model.signals['top.z'].bit_indices, [0, 1, 2, 3])
        self.assertTrue(all('[' not in key for key in graph.model.signals))
        self.assertEqual({e.target for e in graph.connections(TraceSelection('top.z', mode="bit", bits={2}))}, {'top.a', 'top.b'})
        self.assertEqual({e.target for e in graph.connections(TraceSelection('top.z', mode="bit", bits={3}))}, {'top.a', 'top.c'})
        self.assertEqual({state for _, state in parser.connection_paths(graph, 'top.z', {2}, 'backward')},
                         {('top.a', frozenset({0})), ('top.b', frozenset({1}))})

    def test_full_signal_single_bit_and_incremental_expansion(self):
        parser = self.example()
        graph = parser.start('top', 'z', 'backward', (2, 2))
        self.assertEqual(set(graph.model.signals), {'top.z', 'top.a', 'top.b'})
        parser.expand_signal('top', 'z', graph, 'backward', active_bits={3})
        self.assertEqual(graph.bit_expanded[('top.z', 'backward')], {2, 3})
        self.assertEqual(len(graph.edges), 4)
        parser.expand_signal('top', 'z', graph, 'backward', active_bits={2, 3})
        self.assertEqual(len(graph.edges), 4)
        full = parser.start('top', 'z', 'backward', mode='bit')
        self.assertEqual(full.root_bits, {0, 1, 2, 3})
        self.assertEqual({e for e in full.edges if e.kind != 'constant'}, graph.edges)

    def test_offset_ascending_ranges_and_vector_lanes_both_directions(self):
        for upto in (0, 1):
            parser = parser_for(
                {'a': {'bits': [10, 11, 12, 13], 'offset': 4, 'upto': upto},
                 'z': {'bits': [20, 21, 22, 23], 'offset': 4, 'upto': upto}},
                {'buf': cell('$buf', A=[10, 11, 12, 13], Y=[20, 21, 22, 23])})
            for direction, root, target in [('forward', 'a', 'z'), ('backward', 'z', 'a')]:
                graph = parser.start('top', root, direction, (6, 5))
                self.assertEqual(len(graph.model.signals), 2)
                self.assertEqual(len(graph.edges), 1)
                self.assertEqual(mappings(graph, f'top.{root}', f'top.{target}'), {(5, 5), (6, 6)})
                parser.expand_signal('top', root, graph, direction, active_bits={4})
                self.assertEqual(len(graph.edges), 1)
                self.assertEqual(mappings(graph, f'top.{root}', f'top.{target}'), {(4, 4), (5, 5), (6, 6)})
                self.assertEqual(graph.edges, set(e for outgoing in graph.outgoing_edges.values() for e in outgoing.values()))

    def test_hidden_signals_expand_new_bits_and_navigation_keeps_selection(self):
        parser = parser_for(
            {'z': {'bits': [30, 31]}, 'hidden': {'bits': [20, 21], 'hide_name': 1},
             'a': {'bits': [10, 11]}},
            {'one': cell('$buf', A=[20, 21], Y=[30, 31]),
             'two': cell('$buf', A=[10, 11], Y=[20, 21])})
        graph = parser.start('top', 'z', 'backward', (0, 0))
        self.assertEqual(graph.bit_expanded[('top.hidden', 'backward')], {0})
        paths = parser.connection_paths(graph, 'top.z', {1}, 'backward')
        self.assertEqual(len(paths), 1)
        self.assertEqual(paths[0][1], ('top.a', frozenset({1})))
        self.assertEqual(graph.bit_expanded[('top.hidden', 'backward')], {0, 1})
        self.assertEqual(mappings(graph, 'top.hidden', 'top.a'), {(0, 0), (1, 1)})
        paths = parser.connection_paths(graph, 'top.z', {0}, 'backward')
        self.assertEqual(paths[0][1], ('top.a', frozenset({0})))
        steps = parser.connection_paths(graph, 'top.z', {1}, 'backward', True)
        self.assertEqual(steps[0][1], ('top.hidden', frozenset({1})))

    def test_visible_endpoint_stays_unexpanded_until_selected(self):
        parser = parser_for({'z': {'bits': [30]}, 'mid': {'bits': [20]}, 'a': {'bits': [10]}},
                            {'one': cell('$buf', A=[20], Y=[30]),
                             'two': cell('$buf', A=[10], Y=[20])})
        graph = parser.start('top', 'z', 'backward')
        self.assertNotIn('top.a', graph.model.signals)
        self.assertNotIn(('top.mid', 'backward'), graph.bit_expanded)
        parser.connection_paths(graph, 'top.mid', {0}, 'backward')
        self.assertIn('top.a', graph.model.signals)

    def test_hidden_cycle_terminates(self):
        parser = parser_for({'z': {'bits': [20]}, 'h': {'bits': [10], 'hide_name': 1}},
                            {'one': cell('$buf', A=[10], Y=[20]),
                             'two': cell('$buf', A=[20], Y=[10])})
        graph = parser.start('top', 'z', 'backward')
        paths = parser.connection_paths(graph, 'top.z', {0}, 'backward')
        self.assertEqual(paths[0][1], ('top.z', frozenset({0})))
        self.assertFalse(graph.queue)

    def test_hierarchy_maps_indices_and_keeps_instances_separate(self):
        child = {'attributes': {'hdlname': 'abc', 'src': 'abc.sv:2.1'},
                 'ports': {'a': {'bits': [2, 3], 'direction': 'input', 'offset': 4},
                           'z': {'bits': [4, 5], 'direction': 'output', 'offset': 6}},
                 'netnames': {'a': {'bits': [2, 3], 'offset': 4},
                              'z': {'bits': [4, 5], 'offset': 6}},
                 'cells': {'buf': cell('$buf', A=[2, 3], Y=[4, 5])}}
        top = {'netnames': {'a': {'bits': [10, 11]}, 'z': {'bits': [20, 21]}},
               'cells': {name: {'type': 'child', 'port_directions': {'a': 'input', 'z': 'output'},
                                'connections': {'a': [10, 11], 'z': [20, 21]}}
                         for name in ('u1', 'u2')}}
        parser = NetlistJsonParser({'modules': {'top': top, 'child': child}})
        graph = parser.start('top', 'z', 'backward', (1, 1))
        self.assertEqual({e.target for e in graph.edges}, {'top.u1.z', 'top.u2.z'})
        self.assertEqual(mappings(graph, 'top.z', 'top.u1.z'), {(1, 7)})
        paths = parser.connection_paths(graph, 'top.u1.z', {7}, 'backward')
        self.assertEqual(paths[0][1], ('top.u1.a', frozenset({5})))
        paths = parser.connection_paths(graph, 'top.u1.a', {5}, 'backward')
        self.assertEqual(paths[0][1], ('top.a', frozenset({1})))
        forward = parser.start('top', 'a', 'forward', (0, 0))
        self.assertEqual(mappings(forward, 'top.a', 'top.u2.a'), {(0, 4)})
        parser.connection_paths(forward, 'top.u2.a', {4}, 'forward')
        parser.connection_paths(forward, 'top.u2.z', {6}, 'forward')
        self.assertEqual(mappings(forward, 'top.u2.z', 'top.z'), {(6, 0)})
        self.assertEqual(len(parser.find_modules('abc', 'z', 'C:/rtl/abc.sv')), 2)

    def test_mux_control_and_unsupported_cell_dependencies_remain_conservative(self):
        parser = parser_for({'a': {'bits': [10, 11]}, 'b': {'bits': [12, 13]},
                             's': {'bits': [14]}, 'z': {'bits': [20, 21]}},
                            {'mux': cell('$mux', A=[10, 11], B=[12, 13], S=[14], Y=[20, 21])})
        graph = parser.start('top', 'z', 'backward', (1, 1))
        self.assertEqual(mappings(graph, 'top.z', 'top.a'), {(1, 1)})
        self.assertEqual(mappings(graph, 'top.z', 'top.s'), {(1, 0)})
        parser.modules['top']['cells']['mux']['type'] = '$add'
        graph = parser.start('top', 'z', 'backward', (1, 1))
        self.assertEqual(mappings(graph, 'top.z', 'top.a'), {(1, 0), (1, 1)})

    def test_constants_are_not_wires_and_alias_bits_keep_distinct_mappings(self):
        parser = parser_for({'z': {'bits': ['0', '1', 20, 20]}, 'a': {'bits': [10]}},
                            {'buf': cell('$buf', A=[10], Y=[20])})
        graph = parser.start('top', 'z', 'backward', mode='bit')
        self.assertEqual(mappings(graph, 'top.z', 'top.a'), {(2, 0), (3, 0)})
        edges = graph.connections(TraceSelection('top.z', mode="bit", bits={0, 1}))
        self.assertEqual(len(edges), 2)
        self.assertEqual({graph.model.signals[e.target].constant_value for e in edges}, {'0', '1'})
        self.assertTrue(all(e.kind == 'constant' for e in edges))

    def test_direction_tracking_is_independent(self):
        parser = parser_for({'a': {'bits': [10]}, 'z': {'bits': [20]}},
                            {'buf': cell('$buf', A=[10], Y=[20])})
        graph = parser.start('top', 'z', 'backward', mode='bit')
        parser.expand_signal('top', 'z', graph, 'forward', active_bits={0})
        self.assertEqual(len(graph.connections(TraceSelection('top.z', mode="bit", bits={0}), 'backward')), 1)
        self.assertEqual(graph.connections(TraceSelection('top.z', mode="bit", bits={0}), 'forward'), [])

    def test_sequential_metadata_and_data_lane_mapping(self):
        parser = parser_for({'d': {'bits': [10, 11]}, 'clk': {'bits': [12]},
                             'q': {'bits': [20, 21]}},
                            {'reg': cell('$dff', D=[10, 11], CLK=[12], Q=[20, 21])})
        graph = parser.start('top', 'q', 'backward', (1, 1))
        self.assertEqual(mappings(graph, 'top.q', 'top.d'), {(1, 1)})
        self.assertEqual(mappings(graph, 'top.q', 'top.clk'), {(1, 0)})
        self.assertTrue(all(graph.is_sequential(e) for e in graph.edges))

    def test_cli_back_and_root_preserve_selected_bits(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import main as runner

        data = {'modules': {'alu_unit': {
            'attributes': {'src': 'C:/Bhuvanesh/formal_tool/dynamic_rtl_trace/Design/adder_4bit/rtl/adder4bit.sv:1.1'},
            'netnames': {'a': {'bits': [10, 11, 12, 13]}, 'z1': {'bits': [20, 21, 22, 23]}},
            'cells': {'buf': cell('$buf', A=[10, 11, 12, 13], Y=[20, 21, 22, 23])}}}}
        seen = []
        original = NetlistJsonParser.trace

        def record(parser, graph, selection, direction=None, *, step_by_step=False):
            seen.append((selection.signal_id, selection.bits))
            return original(parser, graph, selection, direction, step_by_step=step_by_step)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'netlist.json').write_text(json.dumps(data))
            config = root / 'input.json'
            config.write_text(json.dumps({'rtl': {'workspace': directory},
                                          'yosys': {'executable': 'unused', 'output': directory}}))
            with patch.object(runner, 'INPUT_JSON', config), \
                    patch.object(runner, 'setup_logging', return_value=root / 'run.log'), \
                    patch.object(runner, 'logger'), patch('builtins.print'), \
                    patch('builtins.input', side_effect=['bits 2:1', '1', 'b', '1', 'r', 'q']), \
                    patch.object(NetlistJsonParser, 'trace', record):
                runner.main(run_yosys=False)
        self.assertEqual([node for node, _ in seen],
                         ['alu_unit.z1', 'alu_unit.z1', 'alu_unit.a', 'alu_unit.z1', 'alu_unit.a', 'alu_unit.z1'])
        self.assertEqual([bits for _, bits in seen],
                         [frozenset({1}), *[frozenset({1, 2})] * 4, frozenset({1})])

    def test_streaming_cache_reload_matches_memory_graph(self):
        import json
        import tempfile
        from pathlib import Path
        from rtl_netlist.loading.ijson_loader import IjsonModuleStore

        data = {'modules': {'top': {
            'netnames': {'a': {'bits': [10, 11]}, 'z': {'bits': [20, 21]}},
            'cells': {'buf': cell('$buf', A=[10, 11], Y=[20, 21])}},
            'other': {'netnames': {}, 'cells': {}}}}
        memory = NetlistJsonParser(data)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'netlist.json'
            path.write_text(json.dumps(data))
            with NetlistJsonParser.from_file(path, cache_size=1) as parser:
                parser.build_module_hierarchy()
                self.assertEqual(len(parser.modules._cache), 0)
                temp_path = parser.modules._paths['top']
                for selection in (None, (1, 0), (1, 1)):
                    actual = parser.start('top', 'z', 'backward', selection)
                    expected = memory.start('top', 'z', 'backward', selection)
                    self.assertEqual(actual.edges, expected.edges)
                    self.assertEqual(actual.model.signals, expected.model.signals)
                    parser.modules['other']  # Evict top and verify reload next iteration.
                    self.assertEqual(list(parser.modules._cache), ['other'])
            self.assertTrue(temp_path.exists())  # Persistent cache survives parser.close().
            with self.assertRaises(RuntimeError):
                parser.modules['top']
            path.write_text('{"modules":{"top":{}}')
            with self.assertRaises(ValueError):
                IjsonModuleStore(path)

    def test_all_constant_values_are_terminal_and_selection_filtered(self):
        parser = parser_for({'z': {'bits': ['0', '1', 'x', 'z']},
                             'unrelated': {'bits': ['0', '1', 'x', 'z']}}, {})
        graph = parser.start('top', 'z', 'backward')
        paths = parser.connection_paths(graph, 'top.z', {2, 3}, 'backward')
        self.assertEqual({graph.model.signals[state[0]].constant_value for _, state in paths}, {'x', 'z'})
        self.assertNotIn('top.unrelated', graph.model.signals)
        for _, (node_id, bits) in paths:
            self.assertEqual(parser.connection_paths(graph, node_id, bits, 'backward'), [])
        forward = parser.start('top', 'z', 'forward', (0, 0))
        self.assertEqual(len(forward.edges), 1)
        self.assertEqual(forward.model.signals[next(iter(forward.edges)).target].name, "1'b0")

    def test_cell_constant_inputs_keep_pin_positions_and_lanes(self):
        parser = parser_for({'a': {'bits': [10, 11]}, 'z': {'bits': [20, 21]}},
                            {'and': cell('$and', A=[10, 11], B=['0', '1'], Y=[20, 21])})
        graph = parser.start('top', 'z', 'backward', (1, 1))
        constants = [graph.model.signals[e.target] for e in graph.edges
                     if graph.model.signals[e.target].constant_value is not None]
        self.assertEqual([s.constant_value for s in constants], ['1'])
        self.assertIn(':pin:B:1:', constants[0].id)
        parser.expand_signal('top', 'z', graph, 'backward', active_bits={0})
        self.assertEqual({graph.model.signals[e.target].constant_value
                          for e in graph.connections(TraceSelection('top.z', mode="bit", bits={0}))
                          if graph.model.signals[e.target].constant_value is not None}, {'0'})

    def test_hierarchy_constant_inputs_and_outputs(self):
        child = {'ports': {'a': {'bits': [2], 'direction': 'input'},
                           'z': {'bits': ['1'], 'direction': 'output'}},
                 'netnames': {}, 'cells': {}}
        top = {'netnames': {'z': {'bits': [20]}},
               'cells': {'u': {'type': 'child', 'port_directions': {'a': 'input', 'z': 'output'},
                               'connections': {'a': ['0'], 'z': [20]}}}}
        parser = NetlistJsonParser({'modules': {'top': top, 'child': child}})
        graph = parser.start('top', 'z', 'backward')
        self.assertEqual({graph.model.signals[e.target].constant_value for e in graph.edges}, {'1'})
        graph = parser.start('top.u', 'a', 'backward')
        self.assertEqual({graph.model.signals[e.target].constant_value for e in graph.edges}, {'0'})
        self.assertTrue(all(e.through_cell == 'top:cell:u' for e in graph.edges))

    def test_trace_switches_modes_and_reuses_cached_mappings(self):
        parser = self.example()
        signal = TraceSelection('top.z')
        graph = parser.start_trace(signal, 'backward')
        self.assertEqual(graph.bit_mappings, {})
        self.assertTrue(parser.trace(graph, signal))
        self.assertEqual(graph.bit_mappings, {})

        selected = TraceSelection.for_range(graph.signal('top.z'), 2, 2)
        paths = parser.trace(graph, selected)
        self.assertEqual({end.signal_id for _, end in paths}, {'top.a', 'top.b'})
        self.assertTrue(all(end.mode == 'bit' for _, end in paths))
        cached = dict(graph.bit_mappings)
        with patch.object(parser.trace_engine, '_refine_bits',
                                        side_effect=AssertionError('Recomputed cached bits')):
            self.assertEqual(parser.trace(graph, selected), paths)
            self.assertTrue(parser.trace(graph, signal))
        self.assertEqual(graph.bit_mappings, cached)
        with self.assertRaises(ValueError):
            parser.explore_signal(graph, selected)
        with self.assertRaises(ValueError):
            parser.trace_bits(graph, signal)

    def test_validation(self):
        parser = self.example()
        for value in ((-1, 0), (4, 2), (), (1,), '3:0', (2, 1.5)):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parser.start('top', 'z', 'backward', value)
        for instance, signal, direction in [('missing', 'z', 'backward'),
                                             ('top', 'missing', 'backward'), ('top', 'z', 'invalid')]:
            with self.assertRaises(ValueError):
                parser.start(instance, signal, direction)


if __name__ == '__main__':
    unittest.main()
