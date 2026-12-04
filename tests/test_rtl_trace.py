"""Behavior checks for the readable RTL index pipeline. No Slang install needed.

Run: venv/bin/python -m unittest discover -s tests -v
"""
import contextlib
import io
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from rtl_trace import AstIndex, RtlSignalQuery
from rtl_trace.indexing.semantic_index import SemanticIndex
from rtl_trace.loading.ast_store import AstArray, AstObject, AstStore
from rtl_trace.models import SourceLocation
from testing_env.rtl_trace.scripts.run_rtl_tests import parse_report
from tests.rtl_trace_cases import assignment, declaration, expressions_case, hierarchy_case, reference, selection_case

DFF = Path(__file__).parent / 'fixtures' / 'rtl_trace' / 'dff_ast.json'


class RtlTraceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def open_index(self, document=None):
        path = DFF
        if document is not None:
            path = self.directory / 'example.json'
            path.write_text(json.dumps(document), encoding='utf-8')
        ast = AstIndex.from_file(path, cache_dir=self.directory / 'cache')
        self.addCleanup(ast.close)
        return ast, ast.build_semantic_index()

    def edge_names(self, index, signal, direction='backward'):
        return {(index.signal(edge.source_id).name, index.signal(edge.target_id).name,
                 edge.role, edge.assignment_id) for edge in index.dependencies(signal.id, direction)}

    def test_dff_hierarchy_and_signal_ownership(self):
        ast, index = self.open_index()
        self.assertEqual(index.summary(), dict(instances=2, signals=10, ports=10,
                                              assignments=7, edges=13, issues=0))
        top = list(index.instances())[0]
        self.assertEqual((top.path, top.parent, top.module_name),
                         ('top_module_dff', None, 'top_module_dff'))
        child = list(index.instances(top.path))[0]
        self.assertEqual((child.path, child.module_name), ('top_module_dff.u_dff', 'dff_example'))
        parent_a = index.find_signal(top.path, 'a')
        child_a = index.find_signal(child.path, 'a')
        self.assertNotEqual(parent_a.id, child_a.id)
        q = index.find_signal(child.path, 'q')
        self.assertEqual((q.type, q.direction, q.declaration_id),
                         ('logic[3:0]', 'output', '93825366468720'))
        self.assertEqual(index.resolve(child.path, '93825366468600 q', {}), q.id)
        self.assertEqual(index.resolve(child.path, '93825366468720 q', {}), q.id)
        self.assertIsInstance(ast.root, AstObject)
        self.assertIsInstance(ast.root['members'], AstArray)

    def test_dff_data_control_events_and_constant_write(self):
        _, index = self.open_index()
        q = index.find_signal('top_module_dff.u_dff', 'q')
        self.assertEqual(self.edge_names(index, q), {
            ('clk', 'q', 'event', 1), ('rst_n', 'q', 'event', 1),
            ('rst_n', 'q', 'control', 1), ('clk', 'q', 'event', 2),
            ('rst_n', 'q', 'event', 2), ('rst_n', 'q', 'control', 2),
            ('en', 'q', 'control', 2), ('a', 'q', 'data', 2)})
        assignments = list(index.assignments_for(q.id))
        self.assertEqual([a['id'] for a in assignments], [1, 2])
        self.assertTrue(all(a['nonblocking'] for a in assignments))
        self.assertEqual([a['source'].line for a in assignments], [11, 13])
        self.assertNotIn('data', [role for signal, role in index.accesses(1)])
        self.assertIn((q.id, 'write'), index.accesses(1))
        out = index.find_signal('top_module_dff', 'out')
        self.assertEqual(self.edge_names(index, out), {('q', 'out', 'data', 7)})
        parent_a = index.find_signal('top_module_dff', 'a')
        child_a = index.find_signal('top_module_dff.u_dff', 'a')
        edge = list(index.dependencies(parent_a.id, 'forward'))[0]
        self.assertEqual(edge.target_id, child_a.id)
        self.assertEqual(index.assignment(edge.assignment_id)['kind'], 'port_input')

    def test_source_lookup_roles_and_cli_report(self):
        _, index = self.open_index()
        query = RtlSignalQuery(index, source_base_dir=self.directory)
        source = self.directory.parent / 'rtl' / 'dff.sv'
        q = query.select_source(source, 13, column=13, module='dff_example')
        self.assertEqual(q.name, 'q')
        self.assertEqual(index.occurrence_role(q.id, 13, 13), 'write')
        self.assertEqual(list(query.source_matches(source, 13, column=14)), [])
        en = index.find_signal('top_module_dff.u_dff', 'en')
        self.assertEqual(index.occurrence_role(en.id, 12, 18), 'control')
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            query.print_report(q, line=13, column=13)
        self.assertIn('top_module_dff.u_dff.a (data,', output.getvalue())
        self.assertNotIn('(event,', output.getvalue())
        self.assertNotIn('(control,', output.getvalue())
        with self.assertRaisesRegex(ValueError, 'Direction must'):
            list(index.dependencies(q.id, 'invalid'))

    def test_shared_bodies_generate_scopes_and_arrays(self):
        _, index = self.open_index(hierarchy_case())
        children = list(index.instances('top'))
        self.assertEqual([item.path for item in children],
                         ['top.arr[2]', 'top.arr[3]', 'top.first', 'top.g[1].u', 'top.second'])
        first = index.find_signal('top.first', 'q')
        second = index.find_signal('top.second', 'q')
        self.assertNotEqual(first.id, second.id)
        self.assertEqual(first.declaration_id, second.declaration_id)
        second_a = index.find_signal('top.second', 'a')
        self.assertEqual(index.resolve('top.second', '210 a', {}), second_a.id)
        self.assertEqual(index.resolve('top.second', '211 a', {}), second_a.id)
        for child in children:
            q = index.find_signal(child.path, 'q')
            edges = list(index.dependencies(q.id))
            self.assertEqual(len(edges), 1)
            self.assertEqual(index.signal(edges[0].source_id).instance_path, child.path)
        issues = list(index.issues())
        self.assertEqual(len(issues), 1)
        self.assertIn('Instance body missing', issues[0]['message'])
        # Repeated-body references cannot resolve to an arbitrary sibling.
        self.assertIsNone(index.resolve('top', '120 q', {'kind': 'HierarchicalValue'}))
        self.assertIn('Ambiguous', list(index.issues())[-1]['message'])

    def test_rhs_element_and_range_selectors_are_selection_dependencies(self):
        for kind in ('ElementSelect', 'RangeSelect'):
            with self.subTest(kind=kind):
                _, index = self.open_index(selection_case(kind))
                output = index.find_signal('top', 'selected_bit')
                selector = index.find_signal('top', 'bit_index')
                self.assertEqual(self.edge_names(index, output), {
                    ('bus', 'selected_bit', 'data', 1),
                    ('bit_index', 'selected_bit', 'selection', 1)})
                self.assertEqual(index.occurrence_role(selector.id, 4, 31), 'selection')
                query = RtlSignalQuery(index, source_base_dir=self.directory)
                text = io.StringIO()
                with contextlib.redirect_stdout(text):
                    query.print_report(selector, direction='forward', line=4, column=31)
                self.assertIn('selection reference; no next forward data source', text.getvalue())
                self.assertNotIn('top.selected_bit (', text.getvalue())
                self.assertNotIn('Next source', text.getvalue())
                text = io.StringIO()
                with contextlib.redirect_stdout(text):
                    query.print_report(output, direction='backward', line=4, column=5)
                self.assertIn('top.bus (data,', text.getvalue())
                self.assertIn('top.bit_index (selection,', text.getvalue())

    def test_forward_queries_distinguish_data_and_selection_uses_of_one_signal(self):
        _, index = self.open_index(selection_case(data_index=True))
        selector = index.find_signal('top', 'bit_index')
        query = RtlSignalQuery(index, source_base_dir=self.directory)
        for column, role, excluded in ((31, 'selection', 'data'), (45, 'data', 'selection')):
            with self.subTest(column=column):
                text = io.StringIO()
                with contextlib.redirect_stdout(text):
                    query.print_report(selector, direction='forward', line=4, column=column)
                if role == 'selection':
                    self.assertIn('selection reference; no next forward data source', text.getvalue())
                    self.assertNotIn('Next source', text.getvalue())
                else:
                    self.assertIn(f'top.selected_bit ({role},', text.getvalue())
                self.assertNotIn(f'top.selected_bit ({excluded},', text.getvalue())

    def test_data_next_source_points_to_the_output_write_token(self):
        _, index = self.open_index(selection_case())
        signal = index.find_signal('top', 'bus')
        endpoint = index.find_signal('top', 'selected_bit')
        query = RtlSignalQuery(index, source_base_dir=self.directory)
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            query.print_report(signal, direction='forward', line=4, column=27)
        source = SourceLocation('example.sv', 4, 5)
        self.assertIn(f'Next source index: {endpoint.id}', text.getvalue())
        self.assertIn(f'Next source: {query.location(source)}', text.getvalue())
        self.assertIn('Next module: top', text.getvalue())
        resolved = query.select_source(self.directory / 'example.sv', 4, column=5, module='top')
        self.assertEqual(resolved.id, endpoint.id)

    def test_forward_declaration_next_source_points_to_a_use(self):
        _, index = self.open_index()
        signal = index.find_signal('top_module_dff.u_dff', 'a')
        query = RtlSignalQuery(index, source_base_dir=self.directory)
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            query.print_report(signal, direction='forward', line=5, column=24)
        source = SourceLocation('../rtl/dff.sv', 13, 18)
        self.assertIn(f'Next source index: {signal.id}', text.getvalue())
        self.assertIn(f'Next source: {query.location(source)}', text.getvalue())

    def test_hierarchy_next_sources_resolve_the_reported_endpoint(self):
        _, index = self.open_index()
        query = RtlSignalQuery(index, source_base_dir=self.directory)
        cases = [
            ('top_module_dff', 'a', 'forward', 29, 12, 'top_module_dff.u_dff', 'a', 5, 24),
            ('top_module_dff', 'out', 'backward', 30, 12, 'top_module_dff.u_dff', 'q', 6, 24),
            ('top_module_dff.u_dff', 'q', 'forward', 13, 13, 'top_module_dff', 'out', 30, 12),
        ]
        for owner, name, direction, line, column, target_owner, target, next_line, next_column in cases:
            with self.subTest(target=target_owner + '.' + target):
                signal = index.find_signal(owner, name)
                endpoint = index.find_signal(target_owner, target)
                text = io.StringIO()
                with contextlib.redirect_stdout(text):
                    query.print_report(signal, direction=direction, line=line, column=column)
                source = SourceLocation('../rtl/dff.sv', next_line, next_column)
                self.assertIn(f'Next source index: {endpoint.id}', text.getvalue())
                self.assertIn(f'Next source: {query.location(source)}', text.getvalue())
                matches = query.source_matches(self.directory.parent / 'rtl/dff.sv', next_line,
                                               column=next_column, instance=target_owner)
                self.assertIn(endpoint.id, [match.id for match in matches])

    def test_next_source_skips_invalid_or_different_signal_locations(self):
        _, index = self.open_index(selection_case())
        signal = index.find_signal('top', 'selected_bit')
        query = RtlSignalQuery(index, source_base_dir=self.directory)
        valid = SourceLocation('example.sv', 4, 5)
        self.assertEqual(query.next_source(signal, [SourceLocation(None, None, None),
                         SourceLocation('example.sv', 4, 0),
                         SourceLocation('example.sv', 4, 31), valid]), valid)

    def test_missing_endpoint_coordinates_do_not_invent_a_next_source(self):
        document = selection_case()
        members = document['design']['members'][0]['body']['members']
        members[2]['source_column'] = None
        members[-1]['assignment']['left']['source_column_start'] = None
        _, index = self.open_index(document)
        query = RtlSignalQuery(index, source_base_dir=self.directory)
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            query.print_report(index.find_signal('top', 'bus'), direction='forward', line=4, column=27)
        self.assertIn('Next source: unavailable in AST export', text.getvalue())

    def test_report_parser_keeps_next_location_separate_from_declaration(self):
        text = ('RTL source match 1: top\nSignal: top.a (input, logic, module top)\n'
                'Declared at: example.sv:1:1\n1. top.y (selection, source index 42)\n'
                '   Next source index: 42\n'
                f'   Next source: {Path.cwd() / "example.sv"}:4:5\n'
                '   Next module: top\n   declared at: example.sv:2:3\n')
        dependency = parse_report(text, 0)['matches'][0]['dependencies'][0]
        self.assertEqual(dependency['next_source'], 'example.sv:4:5')
        self.assertEqual(dependency['next_module'], 'top')
        self.assertEqual(dependency['declared'], 'example.sv:2:3')
        self.assertNotIn('next_source_index', dependency)
        unavailable = text.replace(str(Path.cwd() / 'example.sv') + ':4:5', 'unavailable in AST export')
        self.assertIsNone(parse_report(unavailable, 0)['matches'][0]['dependencies'][0]['next_source'])

    def test_control_and_event_forward_occurrences_remain_filtered(self):
        _, index = self.open_index()
        query = RtlSignalQuery(index, source_base_dir=self.directory)
        for name, role in (('en', 'control'), ('clk', 'event')):
            signal = index.find_signal('top_module_dff.u_dff', name)
            file, line, column, _ = next(use for use in index.uses(signal.id) if use[3] == role)
            text = io.StringIO()
            with contextlib.redirect_stdout(text):
                query.print_report(signal, direction='forward', line=line, column=column)
            self.assertIn('this reference only guards or clocks other statements', text.getvalue())
            self.assertNotIn('top_module_dff.u_dff.q (', text.getvalue())

    def test_version_8_cache_rebuilds_selector_roles_without_importing_ast(self):
        ast, index = self.open_index(selection_case())
        selector = index.find_signal('top', 'bit_index')
        original_nodes = index.db.execute('SELECT * FROM nodes').fetchall()
        with index.db:
            index.db.execute("UPDATE rtl_access SET role='data' WHERE signal=? AND role='selection'", (selector.id,))
            index.db.execute("UPDATE rtl_edges SET role='data' WHERE source=? AND role='selection'", (selector.id,))
            index.db.execute("UPDATE rtl_occurrences SET role='data' WHERE signal=? AND role='selection'", (selector.id,))
            index.db.execute('UPDATE rtl_meta SET version=8')
        ast.close()
        with patch.object(AstStore, 'import_json', side_effect=AssertionError('Raw AST was re-imported')):
            with AstIndex.from_file(self.directory / 'example.json', cache_dir=self.directory / 'cache') as reopened:
                self.assertTrue(reopened.store.cache_reused)
                upgraded = reopened.build_semantic_index()
                self.assertFalse(upgraded.cache_reused)
                output = upgraded.find_signal('top', 'selected_bit')
                self.assertEqual(self.edge_names(upgraded, output), {
                    ('bus', 'selected_bit', 'data', 1),
                    ('bit_index', 'selected_bit', 'selection', 1)})
                self.assertEqual(upgraded.db.execute('SELECT * FROM nodes').fetchall(), original_nodes)
                self.assertTrue(reopened.build_semantic_index().cache_reused)

    def test_ternary_selection_concatenation_compound_and_issues(self):
        _, index = self.open_index(expressions_case())
        q = index.find_signal('top', 'q')
        r = index.find_signal('top', 'r')
        edges = self.edge_names(index, q)
        self.assertIn(('select', 'q', 'control', 1), edges)
        self.assertIn(('a', 'q', 'data', 1), edges)
        self.assertIn(('b', 'q', 'data', 1), edges)
        self.assertIn(('q', 'q', 'data', 4), edges)
        self.assertIn(('select', 'r', 'selection', 2), self.edge_names(index, r))
        self.assertIn(('b', 'q', 'data', 3), edges)
        self.assertIn(('b', 'r', 'data', 3), self.edge_names(index, r))
        self.assertEqual(index.accesses(5), [(q.id, 'write')])
        messages = [issue['message'] for issue in index.issues()]
        self.assertEqual(len(messages), 3)
        self.assertTrue(any('Call' in message for message in messages))
        self.assertTrue(any('Case' in message for message in messages))
        self.assertTrue(any('Unresolved symbol' in message for message in messages))

    def test_guards_do_not_leak_to_sibling_statements(self):
        document = expressions_case()
        statements = document['design']['members'][0]['body']['members'][-1]['body']['body']
        first, sibling = statements[:2]
        statements[:] = [dict(kind='Conditional', conditions=[first['right']['conditions'][0]],
                              ifTrue=first), sibling]
        _, index = self.open_index(document)
        r = index.find_signal('top', 'r')
        roles = {edge.role for edge in index.dependencies(r.id)}
        self.assertEqual(roles, {'data', 'selection'})

    def test_deep_statement_nesting_uses_an_explicit_stack(self):
        document = expressions_case()
        block = document['design']['members'][0]['body']['members'][-1]
        assignment = block['body']['body'][0]
        block['body'] = 'NESTED_STATEMENT_PLACEHOLDER'
        depth = 1200
        nested_statement = ('{"kind":"Block","body":' * depth
                            + json.dumps(assignment) + '}' * depth)
        text = json.dumps(document).replace('"NESTED_STATEMENT_PLACEHOLDER"', nested_statement)
        path = self.directory / 'deep.json'
        path.write_text(text, encoding='utf-8')
        with AstIndex.from_file(path, cache_dir=self.directory / 'cache') as ast:
            index = ast.build_semantic_index()
            self.assertEqual(index.summary()['assignments'], 1)
            q = index.find_signal('top', 'q')
            self.assertEqual({edge.role for edge in index.dependencies(q.id)}, {'data', 'control'})

    def test_cache_reuse_and_transaction_rollback(self):
        ast, index = self.open_index()
        self.assertFalse(index.cache_reused)
        reused = ast.build_semantic_index()
        self.assertTrue(reused.cache_reused)
        original = index.summary()
        with patch.object(SemanticIndex, 'VERSION', SemanticIndex.VERSION + 1):
            with patch('rtl_trace.indexing.semantic_index.DependencyIndexer.build',
                       side_effect=RuntimeError('interrupted build')):
                with self.assertRaisesRegex(RuntimeError, 'interrupted build'):
                    ast.build_semantic_index()
        self.assertEqual(index.summary(), original)
        self.assertTrue(ast.build_semantic_index().cache_reused)
        with AstIndex.from_file(DFF, cache_dir=self.directory / 'cache') as reopened:
            self.assertTrue(reopened.store.cache_reused)
            self.assertTrue(reopened.build_semantic_index().cache_reused)
        with AstIndex.from_file(DFF, cache_dir=self.directory / 'cache', rebuild=True) as rebuilt:
            self.assertFalse(rebuilt.store.cache_reused)
            self.assertFalse(rebuilt.build_semantic_index().cache_reused)
            self.assertEqual(rebuilt.build_semantic_index().summary(), original)

    def test_invalid_json_rebuild_preserves_previous_cache(self):
        ast, index = self.open_index(expressions_case())
        path = self.directory / 'example.json'
        cache_path = ast.store.cache_path
        original = index.summary()
        ast.close()
        path.write_text('{"design":', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Invalid AST JSON'):
            AstIndex.from_file(path, cache_dir=self.directory / 'cache', rebuild=True)
        with sqlite3.connect(cache_path) as database:
            self.assertEqual(database.execute('SELECT count(*) FROM rtl_signals').fetchone()[0],
                             original['signals'])

    def test_version_7_cache_upgrade_reuses_raw_ast_and_rolls_back_on_failure(self):
        ast, index = self.open_index()
        original_summary = index.summary()
        original_edges = index.db.execute('SELECT * FROM rtl_edges').fetchall()
        original_nodes = index.db.execute('SELECT * FROM nodes').fetchall()
        # Reconstruct the previous schema in this disposable cache. Its raw AST
        # signature remains valid, so upgrading must not parse JSON again.
        with index.db:
            index.db.execute('ALTER TABLE rtl_instances ADD COLUMN body INTEGER')
            index.db.execute('ALTER TABLE rtl_instances ADD COLUMN scope TEXT')
            index.db.execute('ALTER TABLE rtl_blocks RENAME TO saved_blocks')
            index.db.execute('CREATE TABLE rtl_blocks (node INTEGER, instance TEXT, scope TEXT, kind TEXT)')
            index.db.execute("INSERT INTO rtl_blocks SELECT node,instance,'legacy scope',kind FROM saved_blocks")
            index.db.execute('DROP TABLE saved_blocks')
            index.db.execute('UPDATE rtl_meta SET version=7')
        ast.close()

        with patch.object(AstStore, 'import_json', side_effect=AssertionError('Raw AST was re-imported')):
            with AstIndex.from_file(DFF, cache_dir=self.directory / 'cache') as reopened:
                self.assertTrue(reopened.store.cache_reused)
                with patch('rtl_trace.indexing.semantic_index.DependencyIndexer.build',
                           side_effect=RuntimeError('interrupted upgrade')):
                    with self.assertRaisesRegex(RuntimeError, 'interrupted upgrade'):
                        reopened.build_semantic_index()
                database = reopened.store.connection
                self.assertEqual(database.execute('SELECT version FROM rtl_meta').fetchone(), (7,))
                self.assertIn('body', [row[1] for row in database.execute('PRAGMA table_info(rtl_instances)')])

                upgraded = reopened.build_semantic_index()
                self.assertFalse(upgraded.cache_reused)
                self.assertEqual(upgraded.summary(), original_summary)
                self.assertEqual(database.execute('SELECT * FROM rtl_edges').fetchall(), original_edges)
                self.assertEqual(database.execute('SELECT * FROM nodes').fetchall(), original_nodes)
                self.assertEqual([row[1] for row in database.execute('PRAGMA table_info(rtl_instances)')],
                                 ['path', 'parent', 'module', 'node'])
                self.assertEqual([row[1] for row in database.execute('PRAGMA table_info(rtl_blocks)')],
                                 ['node', 'instance', 'kind'])
                self.assertTrue(reopened.build_semantic_index().cache_reused)

    def test_generated_signal_scope_still_distinguishes_duplicate_names(self):
        document = expressions_case()
        members = document['design']['members'][0]['body']['members']
        members.append(dict(kind='GenerateBlock', name='g', members=[
            declaration('q', 60),
            dict(kind='ContinuousAssign', assignment=assignment(reference(60, 'q'), reference(10, 'a')))]))
        _, index = self.open_index(document)
        with self.assertRaisesRegex(ValueError, 'Ambiguous signal'):
            index.find_signal('top', 'q')
        outer = index.find_signal('top', 'q', scope='top')
        generated = index.find_signal('top', 'q', scope='top.g')
        self.assertNotEqual(outer.id, generated.id)
        self.assertEqual(generated.scope, 'top.g')
        dependencies = list(index.dependencies(generated.id))
        self.assertEqual(len(dependencies), 1)
        self.assertEqual(index.signal(dependencies[0].source_id).name, 'a')


if __name__ == '__main__':
    unittest.main()
