"""Integration tests compile real RTL with the installed standalone Slang."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from rtl_source_trace import SourceIndex
from rtl_source_trace.trace_engine import trace
from rtl_source_trace.schematic import schematic
from rtl_source_trace.navigator import navigate, choose_selection

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ast_export', ROOT / 'pyslang/dump_ast.py')
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


def executable():
    configured = json.loads((ROOT / 'data/input.json').read_text())['yosys']['executable']
    path = Path(configured).with_name('slang.exe')
    return str(path) if path.is_file() else shutil.which('slang')


@unittest.skipUnless(executable(), 'Standalone SystemVerilog Slang is not installed')
class RtlTraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temp.name)
        for name in ('example.sv', 'dff.sv'):
            shutil.copyfile(ROOT / 'tests/rtl_trace' / name, cls.folder / name)
        (cls.folder / 'sources.f').write_text('example.sv\n')
        cls.ast = export.dump_source_ast(executable(), cls.folder / 'sources.f', top='trace_top')
        cls.index = SourceIndex.from_file(cls.ast)
        (cls.folder / 'dff.f').write_text('dff.sv\n')
        cls.dff_ast = export.dump_source_ast(executable(), cls.folder / 'dff.f', cls.folder / 'dff.json', top='dff_example')
        cls.dff = SourceIndex.from_file(cls.dff_ast)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def selected(self, symbol):
        return dict(symbol=symbol, occurrences=[])

    def reached(self, index, symbol, direction='forward', **kwargs):
        result = trace(index, self.selected(symbol), direction, **kwargs)
        return {r['symbol'] for r in result['endpoints']}

    def test_dff_drivers_and_loads(self):
        self.assertEqual(self.reached(self.dff, 'dff_example.q', 'backward'), {'dff_example.d'})
        self.assertEqual(self.reached(self.dff, 'dff_example.q'), {'dff_example.vc'})
        self.assertEqual(self.reached(self.dff, 'dff_example.vc', 'backward'), {'dff_example.q'})

    def test_source_occurrence_and_end_exclusive(self):
        selected = self.dff.select(self.folder / 'dff.sv', 5, 10, 'dff_example')
        self.assertEqual(selected['symbol'], 'dff_example.q')
        self.assertTrue(all(o['role'] == 'read' for o in selected['occurrences']))
        with self.assertRaisesRegex(ValueError, 'No indexed'):
            self.dff.select(self.folder / 'dff.sv', 5, 11)

    def test_shared_body_instances_remain_distinct(self):
        self.assertEqual(self.reached(self.index, 'trace_top.u0.a'), {'trace_top.u0.y'})
        self.assertEqual(self.reached(self.index, 'trace_top.u1.a'), {'trace_top.u1.y'})
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            self.index.select(self.folder / 'example.sv', 23, 17)
        selected = self.index.select(self.folder / 'example.sv', 23, 17, 'trace_top.u1')
        self.assertEqual(selected['symbol'], 'trace_top.u1.a')

    def test_hierarchy_inputs_and_outputs(self):
        self.assertIn('trace_top.u0.a', self.reached(self.index, 'trace_top.a'))
        self.assertIn('trace_top.t', self.reached(self.index, 'trace_top.u0.y'))
        self.assertIn('trace_top.y', self.reached(self.index, 'trace_top.u1.y'))
        reached = self.reached(self.index, 'trace_top.q', 'backward', depth=4)
        self.assertIn('trace_top.a', reached)
        self.assertNotIn('trace_top.b', reached)

    def test_control_and_event_filters(self):
        self.assertEqual(self.reached(self.dff, 'dff_example.clk'), set())
        self.assertEqual(self.reached(self.dff, 'dff_example.clk', include_events=True), {'dff_example.q', 'dff_example.vc'})
        self.assertIn('trace_top.u0.y', self.reached(self.index, 'trace_top.u0.sel'))
        self.assertEqual(self.reached(self.index, 'trace_top.u0.sel', include_control=False), set())

    def test_expressions_slices_case_and_selectors(self):
        reached = self.reached(self.index, 'trace_top.uv.z', 'backward')
        self.assertEqual(reached, {'trace_top.uv.a', 'trace_top.uv.b', 'trace_top.uv.idx', 'trace_top.uv.sel'})
        data_only = self.reached(self.index, 'trace_top.uv.z', 'backward', include_control=False)
        self.assertEqual(data_only, {'trace_top.uv.a', 'trace_top.uv.b'})
        self.assertEqual(self.index.diagnostics, [])

    def test_initializers_and_continuous_assignments(self):
        init = [o for o in self.dff.operations.values() if o['kind'] == 'initializer']
        self.assertEqual(len(init), 1)
        self.assertIn('trace_top.alias_t', self.reached(self.index, 'trace_top.t'))

    def test_occurrence_restricts_load_branch(self):
        file = self.folder / 'example.sv'
        # t on the RHS of the continuous assignment, not its register load.
        selected = self.index.select(file, 19, 19, 'trace_top')
        result = trace(self.index, selected, occurrence_only=True)
        self.assertEqual({r['symbol'] for r in result['endpoints']}, {'trace_top.alias_t'})

    def test_schematic_source_round_trip(self):
        selected = self.dff.select(self.folder / 'dff.sv', 5, 10, 'dff_example')
        graph = schematic(self.dff, trace(self.dff, selected))
        operation = next(n for n in graph['nodes'] if n['node_type'] == 'operation')
        self.assertEqual(operation['source']['line'], 5)
        self.assertTrue(operation['sequential'])
        self.assertTrue(any(n['selected'] and n['id'] == 'dff_example.q' for n in graph['nodes']))
    def test_cli_navigation_and_history(self):
        commands = iter(['source', '1', 'b', 'backward', 'source 1', 'r', 'events on', 'control off', 'depth 2', 'bits 1', 'q'])
        output = []
        navigate(self.dff, self.selected('dff_example.q'), read=lambda _: next(commands), write=output.append)
        text = '\n'.join(output)
        self.assertIn('Current: dff_example.vc', text)
        self.assertIn('Current: dff_example.q | backward', text)
        self.assertIn('dff_example.d', text)
        self.assertIn('q <= d;', text)
        self.assertIn('Exact bit tracing is not supported', text)

    def test_cli_signal_selection_and_process(self):
        selection = choose_selection(self.dff, instance='dff_example', signal='q')
        self.assertEqual(selection['symbol'], 'dff_example.q')
        result = subprocess.run([str(Path(__import__('sys').executable)), '-m', 'rtl_source_trace',
                                 '--ast', str(self.dff_ast), '--instance', 'dff_example',
                                 '--signal-name', 'q'], input='1\nb\nbackward\nq\n',
                                capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Current: dff_example.vc', result.stdout)
        self.assertIn('dff_example.d', result.stdout)

    def test_stale_source_rejected(self):
        source = self.folder / 'dff.sv'
        original = source.read_bytes()
        try:
            source.write_bytes(original + b'\n// change\n')
            with self.assertRaisesRegex(ValueError, 'regenerate AST'):
                SourceIndex.from_file(self.dff_ast)
        finally:
            source.write_bytes(original)

    def test_unsupported_construct_is_reported(self):
        data = json.loads(self.dff_ast.read_text())
        members = data['design']['members'][1]['body']['members']
        members.append(dict(kind='Function', name='unhandled'))
        index = SourceIndex(data, self.folder)
        self.assertTrue(any(d['kind'] == 'unsupported_member' for d in index.diagnostics))

    def test_cycle_terminates_and_depth_validated(self):
        index = SourceIndex(json.loads(self.dff_ast.read_text()), self.folder)
        index.operations['feedback'] = dict(id='feedback', source=None)
        index.edges.extend([dict(source='dff_example.vc', target='feedback', kind='data', operation='feedback'),
                            dict(source='feedback', target='dff_example.q', kind='write', operation='feedback')])
        result = trace(index, self.selected('dff_example.q'), depth=100)
        self.assertLessEqual(len(result['nodes']), 6)
        with self.assertRaises(ValueError): trace(index, self.selected('dff_example.q'), depth=0)

    def test_invalid_export_retains_previous_json(self):
        output = self.folder / 'bad.json'
        output.write_text('{"previous": true}')
        bad = self.folder / 'bad.f'
        bad.write_text('missing.sv\n')
        with self.assertRaises(RuntimeError): export.dump_source_ast(executable(), bad, output)
        self.assertEqual(json.loads(output.read_text()), {'previous': True})
        self.assertTrue(output.with_suffix('.log').is_file())


if __name__ == '__main__': unittest.main()

