"""Gate-aware harness regressions; repository cases and baselines stay untouched."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from case_catalog import select_cases
from suite_policy import validate_metadata, validate_checkpoint, validate_suite_prompt
import generate_test_plan
import run_graph_tests as runner


# A real CLI fixture using an in-memory structural netlist, avoiding RTL synthesis
# and persistent loader caches. Gate expansion still executes real Yosys.
APPLICATION = '''
import sys
from rtl_netlist import NetlistJsonParser, TraceSelection
from rtl_netlist.cli.navigator import navigate
def option(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
ports = {'a': {'direction': 'input', 'bits': [2]},
         'b': {'direction': 'input', 'bits': [3]},
         'y': {'direction': 'output', 'bits': [4]}}
cell = {'type': '$and', 'parameters': {'A_WIDTH': 1, 'B_WIDTH': 1, 'Y_WIDTH': 1,
                                     'A_SIGNED': 0, 'B_SIGNED': 0},
        'port_directions': {'A': 'input', 'B': 'input', 'Y': 'output'},
        'connections': {'A': [2], 'B': [3], 'Y': [4]}}
class Modules(dict):
    metadata = {'top': {'attributes': {'top': '1'}, 'cell_types': []}}
parser = NetlistJsonParser({'modules': Modules({'top': {'ports': ports,
    'netnames': {name: {'hide_name': 0, 'bits': port['bits']} for name, port in ports.items()},
    'cells': {'and_cell': cell}}})})
parser.build_module_hierarchy()
selection = TraceSelection('top.' + option('--signal-name', 'a'))
if option('--bit-range', 'None') != 'None':
    selection = TraceSelection(selection.signal_id, mode='bit', bits={0})
direction = option('--direction', 'forward')
graph = parser.start_trace(selection, direction)
navigate(parser, graph, direction)
'''


class PolicyTests(unittest.TestCase):
    def test_fixed_suite_checks_intermediate_prompt(self):
        case = {'suite': 'gate_bit_forward'}
        graph = {'current': {'mode': 'signal', 'direction': 'forward'}}
        with self.assertRaisesRegex(ValueError, 'unexpected mode/direction'):
            validate_suite_prompt(case, graph, [])

    def test_gate_checkpoint_cannot_silently_stay_structural(self):
        graph = {'current': {'mode': 'signal', 'direction': 'forward'}}
        with self.assertRaisesRegex(ValueError, 'require an expanded cell'):
            validate_checkpoint({'suite': 'gate_signal_forward'}, {}, graph, [])
        with self.assertRaisesRegex(ValueError, 'expanded cells belong'):
            validate_suite_prompt({'suite': 'structural_signal_forward'}, graph,
                                  [{'view': 'gate'}])

    def test_unknown_suite_and_assertion_metadata_fail(self):
        with self.assertRaisesRegex(ValueError, 'Unknown suite'):
            validate_metadata({'suite': 'gates'})
        with self.assertRaisesRegex(ValueError, 'expected_cell_views'):
            validate_metadata({'expected_cell_views': {'top:cell:a': 'expanded'}})

    def test_suite_selection_order_and_legacy(self):
        with tempfile.TemporaryDirectory() as directory:
            files = []
            for number, suite in enumerate((None, 'gate_bit_forward', 'structural_signal_forward'), 1):
                file = Path(directory) / f'C{number:03d}.json'
                file.write_text(json.dumps({'suite': suite}))
                files.append(file)
            self.assertEqual(select_cases(files, suite='gate_bit_forward'), [files[1]])
            self.assertEqual(select_cases(files, ordered_suites=True), [files[2], files[1], files[0]])


@unittest.skipUnless(shutil.which('yosys'), 'Real Yosys needed for gate CLI tests')
class GateHarnessTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.base = root / 'testing_env' / 'schematic'
        self.case_file = self.base / 'cases' / 'TC001' / 'C001.json'
        self.case_file.parent.mkdir(parents=True)
        (root / 'main.py').write_text(APPLICATION)
        for module, attribute, value in (
                (runner, 'ROOT', root), (runner, 'BASE', self.base),
                (runner, 'RESULTS', self.base / 'results'),
                (generate_test_plan, 'BASE', self.base)):
            patcher = patch.object(module, attribute, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(runner, 'update_html_report')
        patcher.start()
        self.addCleanup(patcher.stop)

    def write_case(self, suite, steps, direction='forward', bit=False):
        self.case = {'test_id': 'C001', 'suite': suite, 'coverage_ids': ['GATE-AND'],
                     'arguments': {'yosys': False, 'signal_name': 'y' if direction == 'backward' else 'a',
                                   'direction': direction, 'bit_range': '0' if bit else 'None'},
                     'timeout_seconds': 180, 'steps': steps}
        self.case_file.write_text(json.dumps(self.case))

    def step(self, commands, view, number):
        return {'checkpoint': f'CP{number:02d}', 'coverage_ids': [f'GATE-AND-{number}'],
                'inputs': commands, 'expected_cell_views': {'top:cell:and_cell': view},
                'expected_file': f'expected/C001_CP{number:02d}.json'}

    def test_real_gate_suites_record_approve_compare(self):
        for mode in ('signal', 'bit'):
            for direction in ('forward', 'backward'):
                with self.subTest(mode=mode, direction=direction):
                    self.write_case(f'gate_{mode}_{direction}', [
                        self.step(['gates 1'], 'gate', 1), self.step(['q'], 'gate', 2)],
                        direction=direction, bit=mode == 'bit')
                    recorded = runner.run_case(self.case_file, record=True)
                    self.assertTrue(recorded['passed'], recorded.get('error'))
                    actual_file = self.base / 'results/TC001/C001/actual.json'
                    snapshots = json.loads(actual_file.read_text())
                    self.assertTrue(any(c['cell_type'].startswith('$_')
                                        for c in snapshots[0]['graph']['cells']))
                    runner.approve_case(self.case_file)
                    compared = runner.run_case(self.case_file)
                    self.assertEqual(compared['status'], 'PASS', compared.get('error'))

    def test_expand_collapse_repeat_and_invalid_number(self):
        steps = [self.step(['cells'], 'structural', 1),
                 self.step(['gates 1'], 'gate', 2),
                 self.step(['gates 999'], 'gate', 3),
                 self.step(['gates 1'], 'gate', 4),
                 self.step(['structural 1'], 'structural', 5),
                 self.step(['gates 1'], 'gate', 6),
                 self.step(['structural all', 'q'], 'structural', 7)]
        self.write_case('transitions', steps)
        recorded = runner.run_case(self.case_file, record=True)
        self.assertTrue(recorded['passed'], recorded.get('error'))
        folder = self.base / 'results/TC001/C001'
        snapshots = json.loads((folder / 'actual.json').read_text())
        self.assertEqual(snapshots[0]['graph'], snapshots[4]['graph'])
        self.assertEqual(snapshots[0]['graph'], snapshots[6]['graph'])
        self.assertEqual(snapshots[1]['graph'], snapshots[2]['graph'])
        self.assertEqual(snapshots[1]['graph'], snapshots[3]['graph'])
        self.assertIn('Cannot switch cell view', (folder / 'console.log').read_text())
        runner.approve_case(self.case_file)
        self.assertTrue(runner.run_case(self.case_file)['passed'])
        report = (self.base / 'reports/TC001/C001/TEST_PLAN.html').read_text()
        self.assertIn('transitions', report)
        self.assertIn('GATE-AND-1', report)

    def test_failed_expansion_blocks_candidate_and_marks_remaining_not_run(self):
        self.write_case('gate_signal_forward', [self.step(['gates 999'], 'gate', 1),
                                               self.step(['q'], 'gate', 2)])
        result = runner.run_case(self.case_file, record=True)
        self.assertFalse(result['passed'])
        self.assertEqual(result['checkpoints'][1]['status'], 'NOT_RUN')
        self.assertFalse((self.base / 'results/TC001/C001/candidate_expected.json').exists())

    def test_approval_rejects_missing_view_metadata_and_changed_case(self):
        self.write_case('gate_signal_forward', [self.step(['gates 1', 'q'], 'gate', 1)])
        self.assertTrue(runner.run_case(self.case_file, record=True)['passed'])
        candidate_file = self.base / 'results/TC001/C001/candidate_expected.json'
        candidate = json.loads(candidate_file.read_text())
        del candidate['graphs'][0]['cell_views']
        candidate_file.write_text(json.dumps(candidate))
        with self.assertRaisesRegex(ValueError, 'require cell_views'):
            runner.approve_case(self.case_file)
        self.case_file.write_text(self.case_file.read_text() + '\n')
        with self.assertRaisesRegex(ValueError, 'Case changed'):
            runner.approve_case(self.case_file)
        self.assertFalse((self.case_file.parent / 'expected').exists())


if __name__ == '__main__':
    unittest.main()
