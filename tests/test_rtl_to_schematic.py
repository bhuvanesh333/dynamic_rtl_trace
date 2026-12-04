"""Source-to-schematic routing and identity mapping, without installed HDL tools."""
from contextlib import redirect_stdout
from copy import deepcopy
from dataclasses import replace
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from configuration import AppConfig, DesignConfig, RtlTraceConfig, SchematicConfig
from cross_probe import RtlSourceSelection, SourceToNetlistMapper
from cross_probe.source_to_netlist import source_path_key
from main import TraceApplication, parse_arguments
from rtl_netlist import NetlistJsonParser
from rtl_trace import AstIndex

DFF_AST = Path(__file__).parent / 'fixtures' / 'rtl_trace' / 'dff_ast.json'
TOP = 'top_module_dff'
CHILD = TOP + '.u_dff'
LEAF = 'dff_example$' + CHILD


def module(ports, locations, *, top=False):
    return {
        'attributes': {'src': '../rtl/dff.sv:' + ('19.8' if top else '1.8'),
                       **({'top': '1'} if top else {})},
        'ports': {name: {'direction': direction, 'bits': bits}
                  for name, direction, bits in ports},
        'netnames': {name: {'bits': bits, 'hide_name': 0,
                           'attributes': {'hdlname': name, 'src': '../rtl/dff.sv:' + locations[name]}}
                     for name, direction, bits in ports},
        'cells': {},
    }


def dff_netlist():
    top = module([('clk', 'input', [2]), ('rst_n', 'input', [3]), ('en', 'input', [4]),
                  ('a', 'input', [5, 6, 7, 8]), ('out', 'output', [9, 10, 11, 12])],
                 dict(clk='20.18', rst_n='20.23', en='20.30', a='21.24', out='22.24'), top=True)
    leaf = module([('clk', 'input', [20]), ('rst_n', 'input', [21]), ('en', 'input', [22]),
                   ('a', 'input', [23, 24, 25, 26]), ('q', 'output', [27, 28, 29, 30])],
                  dict(clk='2.18', rst_n='3.18', en='4.18', a='5.24', q='6.24'))
    top['cells']['u_dff'] = {
        'type': LEAF,
        'port_directions': dict(clk='input', rst_n='input', en='input', a='input', q='output'),
        'connections': dict(clk=[2], rst_n=[3], en=[4], a=[5, 6, 7, 8], q=[9, 10, 11, 12]),
    }
    leaf['cells']['register'] = {
        'type': '$dff', 'port_directions': dict(CLK='input', D='input', Q='output'),
        'connections': dict(CLK=[20], D=[23, 24, 25, 26], Q=[27, 28, 29, 30]),
        'parameters': {'WIDTH': '100', 'CLK_POLARITY': '1'},
    }
    return {'modules': {TOP: top, LEAF: leaf}}


class SourceToSchematicTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.rtl = self.directory / 'rtl'
        self.output = self.directory / 'build'
        self.rtl.mkdir()
        self.output.mkdir()
        self.ast_path = self.output / 'ast_source.json'
        self.netlist_path = self.output / 'netlist.json'
        self.ast_path.write_bytes(DFF_AST.read_bytes())
        self.netlist_path.write_text(json.dumps(dff_netlist()), encoding='utf-8')
        self.config = AppConfig(
            design=DesignConfig(workspace=self.rtl, output_dir=self.output),
            rtl_trace=RtlTraceConfig(enabled=False, direction='backward',
                select=dict(file=str(self.rtl / 'dff.sv'), line=21, column=24)),
            schematic=SchematicConfig(enabled=False, direction='forward'),
            rtl_to_schematic=True,
        )

    def source_selection(self, instance=TOP, name='a'):
        with AstIndex.from_file(self.ast_path) as ast:
            index = ast.build_semantic_index()
            signal = index.find_signal(instance, name)
            return RtlSourceSelection(signal, index.get_instance(instance).module_name,
                                      source_path_key(signal.source.file, self.output))

    def parser(self, netlist=None):
        if netlist is not None:
            self.netlist_path.write_text(json.dumps(netlist), encoding='utf-8')
        parser = NetlistJsonParser.from_file(self.netlist_path)
        self.addCleanup(parser.close)
        return parser

    def run_application(self):
        output = io.StringIO()
        with redirect_stdout(output), patch('main.navigate') as navigate:
            TraceApplication(self.config).run()
        return output.getvalue(), navigate

    def test_true_opens_original_signal_without_rtl_dependency_report(self):
        self.config.schematic.select = {'module': 'ignored', 'signal': 'ignored'}
        with patch('main.RtlSignalQuery.print_report', side_effect=AssertionError('RTL report was called')):
            output, navigate = self.run_application()
        graph = navigate.call_args.args[1]
        self.assertEqual(graph.root_selection.signal_id, TOP + '.a')
        self.assertEqual(graph.direction, 'backward')  # Source mode owns the direction.
        self.assertIn('Schematic root: ' + TOP + '.a', output)
        self.assertEqual(navigate.call_count, 1)

    def test_reference_selection_starts_at_rhs_not_at_its_destination(self):
        self.config.rtl_trace.select.update(line=13, column=18)
        self.config.rtl_trace.direction = 'forward'
        _, navigate = self.run_application()
        self.assertEqual(navigate.call_args.args[1].root_selection.signal_id, CHILD + '.a')

    def test_event_and_control_references_open_the_selected_signal(self):
        self.config.rtl_trace.direction = 'forward'
        for line, column, name in [(9, 25, 'clk'), (12, 18, 'en')]:
            with self.subTest(name=name):
                self.config.rtl_trace.select.update(line=line, column=column)
                _, navigate = self.run_application()
                self.assertEqual(navigate.call_args.args[1].root_selection.signal_id, CHILD + '.' + name)

    def test_canceling_source_choice_does_not_open_schematic(self):
        selected = self.source_selection()
        application = TraceApplication(self.config)
        with redirect_stdout(io.StringIO()), patch('builtins.input', return_value='q'), \
                patch.object(application, 'run_rtl_trace', return_value=[selected, selected]), \
                patch.object(application, 'run_schematic') as schematic:
            application.run()
        schematic.assert_not_called()

    def test_false_preserves_rtl_report_only(self):
        self.config.rtl_to_schematic = False
        self.config.rtl_trace.enabled = True
        output, navigate = self.run_application()
        navigate.assert_not_called()
        self.assertIn('Signal: ' + TOP + '.a', output)
        self.assertIn('Backward dependencies:', output)

    def test_false_preserves_standalone_schematic_selection(self):
        self.config.rtl_to_schematic = False
        self.config.schematic.enabled = True
        self.config.schematic.select = dict(module=TOP, signal='out')
        _, navigate = self.run_application()
        graph = navigate.call_args.args[1]
        self.assertEqual(graph.root_selection.signal_id, TOP + '.out')
        self.assertEqual(graph.direction, 'forward')

    def test_missing_source_signal_reports_location_instead_of_opening_schematic(self):
        self.config.rtl_trace.select.update(line=25, column=17)
        with redirect_stdout(io.StringIO()), patch('main.navigate') as navigate:
            with self.assertRaisesRegex(ValueError, 'No indexed signal at .*:25:17'):
                TraceApplication(self.config).run()
        navigate.assert_not_called()

    def test_repeated_instances_prompt_and_keep_the_chosen_instance(self):
        ast = json.loads(self.ast_path.read_text())
        members = ast['design']['members'][1]['body']['members']
        first = next(node for node in members if node.get('kind') == 'Instance')
        second = deepcopy(first)
        second['name'] = 'u_second'
        second['body'] = str(first['body']['addr']) + ' dff_example'
        members.append(second)
        self.ast_path.write_text(json.dumps(ast))
        netlist = dff_netlist()
        netlist['modules'][TOP]['cells']['u_second'] = deepcopy(netlist['modules'][TOP]['cells']['u_dff'])
        self.netlist_path.write_text(json.dumps(netlist))
        self.config.rtl_trace.select.update(line=6, column=24, module='dff_example')
        with patch('builtins.input', side_effect=['invalid', '2']):
            output, navigate = self.run_application()
        self.assertIn('Invalid selection', output)
        self.assertEqual(navigate.call_args.args[1].root_selection.signal_id, TOP + '.u_second.q')

    def test_shared_scope_names_do_not_fall_back_to_another_signal(self):
        selected = self.source_selection()
        selected = replace(selected, signal=replace(selected.signal, scope=TOP + '.g[0]'))
        mapper = SourceToNetlistMapper(self.parser(), source_base_dir=self.output)
        with self.assertRaisesRegex(ValueError, 'No matching netlist signal'):
            mapper.resolve(selected)  # The unscoped a must not be selected instead.

    def test_generated_scope_and_renamed_signal_use_hdlname(self):
        selected = self.source_selection()
        selected = replace(selected, signal=replace(selected.signal, scope=TOP + '.g[0]'))
        netlist = dff_netlist()
        netlist['modules'][TOP]['netnames']['renamed'] = {
            'bits': [31, 32, 33, 34],
            'attributes': {'hdlname': 'g[0] a', 'src': '../rtl/dff.sv:21.24'},
        }
        mapper = SourceToNetlistMapper(self.parser(netlist), source_base_dir=self.output)
        self.assertEqual(mapper.resolve(selected).id, TOP + '.renamed')

    def test_escaped_instance_path_maps_to_raw_netlist_path(self):
        selected = self.source_selection(CHILD, 'q')
        selected = replace(selected, signal=replace(selected.signal,
                           instance_path=TOP + '.\\odd.name ', scope=TOP + '.\\odd.name '))
        netlist = dff_netlist()
        netlist['modules'][TOP]['cells']['odd.name'] = netlist['modules'][TOP]['cells'].pop('u_dff')
        mapper = SourceToNetlistMapper(self.parser(netlist), source_base_dir=self.output)
        self.assertEqual(mapper.resolve(selected).id, TOP + '.odd.name.q')

    def test_ambiguous_netlist_names_are_not_silently_chosen(self):
        netlist = dff_netlist()
        nets = netlist['modules'][TOP]['netnames']
        nets['another_a'] = deepcopy(nets['a'])
        mapper = SourceToNetlistMapper(self.parser(netlist), source_base_dir=self.output)
        with self.assertRaisesRegex(ValueError, 'Ambiguous netlist mapping'):
            mapper.resolve(self.source_selection())

    def test_mismatched_declaration_rejects_stale_mapping(self):
        netlist = dff_netlist()
        netlist['modules'][TOP]['netnames']['a']['attributes']['src'] = '../rtl/dff.sv:99.24'
        mapper = SourceToNetlistMapper(self.parser(netlist), source_base_dir=self.output)
        with self.assertRaisesRegex(ValueError, 'declaration locations differ'):
            mapper.resolve(self.source_selection())

    def test_missing_instance_and_module_mismatch_are_explicit(self):
        selected = self.source_selection()
        mapper = SourceToNetlistMapper(self.parser(), source_base_dir=self.output)
        with self.assertRaisesRegex(ValueError, 'No netlist instance'):
            mapper.resolve(replace(selected, signal=replace(selected.signal,
                           instance_path='other', scope='other')))
        with self.assertRaisesRegex(ValueError, 'module mismatch'):
            mapper.resolve(replace(selected, module_name='other_module'))

    def test_source_mode_can_start_in_bit_mode(self):
        self.config.schematic.select = {'bits': '2:1'}
        _, navigate = self.run_application()
        selection = navigate.call_args.args[1].root_selection
        self.assertEqual((selection.mode, selection.bits), ('bit', frozenset({1, 2})))

    def test_flag_validation_and_required_source_input(self):
        for value in ('true', 1, None):
            with self.subTest(value=value):
                self.config.rtl_to_schematic = value
                with self.assertRaisesRegex(ValueError, 'rtl_to_schematic must be'):
                    self.config.validate()
        self.config.rtl_to_schematic = True
        self.config.rtl_trace.select.pop('column')
        with self.assertRaisesRegex(ValueError, 'rtl_trace.select.column is required'):
            self.config.validate()

    def test_config_default_and_cli_on_off_override(self):
        config_path = self.directory / 'config.json'
        document = {
            'rtl_to_schematic': True,
            'design': {'workspace': str(self.rtl), 'output_dir': str(self.output)},
            'rtl_trace': {'enabled': True, 'select': self.config.rtl_trace.select},
            'schematic': {'enabled': False},
        }
        config_path.write_text(json.dumps(document))
        self.assertTrue(parse_arguments(['--config', str(config_path)]).rtl_to_schematic)
        self.assertFalse(parse_arguments(['--config', str(config_path), '--no-rtl-to-schematic']).rtl_to_schematic)
        document.pop('rtl_to_schematic')
        config_path.write_text(json.dumps(document))
        self.assertFalse(parse_arguments(['--config', str(config_path)]).rtl_to_schematic)
        self.assertTrue(parse_arguments(['--config', str(config_path), '--rtl-to-schematic']).rtl_to_schematic)


if __name__ == '__main__':
    unittest.main()
