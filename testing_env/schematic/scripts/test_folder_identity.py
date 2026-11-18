"""Regression checks for folder-local case selection and candidate isolation."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from case_catalog import case_files, case_key, find_case, select_cases
import run_graph_tests


class FolderIdentityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cases = self.root / 'testing_env' / 'schematic' / 'cases'
        self.files = []
        for group in ('TC001', 'TC002'):
            file = self.cases / group / 'C001.json'
            file.parent.mkdir(parents=True)
            case = {'test_id': 'C001', 'arguments': {
                'rtl_workspace': f'Design/{group}/rtl',
                'yosys_output': f'Design/{group}/yosys_file'},
                'steps': [{'inputs': ['q'], 'expected_file': 'expected/C001_CP01.json'}]}
            file.write_text(json.dumps(case))
            self.files.append(file)

    def test_duplicate_local_ids_and_isolated_artifacts(self):
        self.assertEqual(case_files(self.cases), self.files)
        self.assertNotEqual(case_key(self.files[0]), case_key(self.files[1]))
        self.assertEqual(find_case(self.cases, 'C001', 'TC002'), self.files[1])
        self.assertEqual(select_cases(self.files, 'TC001'), [self.files[0]])

    def test_ambiguous_id_and_missing_folder_fail(self):
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            find_case(self.cases, 'C001')
        with self.assertRaisesRegex(ValueError, 'No matching'):
            select_cases(self.files, 'TC099', 'C001')

    def test_cross_folder_candidate_rejected_before_baseline_write(self):
        file = self.files[1]
        candidate_dir = self.root / 'results' / case_key(file)
        candidate_dir.mkdir(parents=True)
        (candidate_dir / 'candidate_expected.json').write_text(json.dumps({
            'test_folder': 'TC001', 'test_id': 'C001',
            'snapshot_format_version': 2,
            'case_sha256': hashlib.sha256(file.read_bytes()).hexdigest(), 'graphs': []}))
        with patch.object(run_graph_tests, 'RESULTS', self.root / 'results'):
            with self.assertRaisesRegex(ValueError, 'different folder'):
                run_graph_tests.approve_case(file)
        self.assertFalse((file.parent / 'expected').exists())

    def test_shared_expected_file_within_folder_rejected(self):
        case = json.loads(self.files[0].read_text())
        case['steps'].append(dict(case['steps'][0]))
        self.files[0].write_text(json.dumps(case))
        with self.assertRaisesRegex(ValueError, 'shared by checkpoints'):
            case_files(self.cases)


if __name__ == '__main__':
    unittest.main()
