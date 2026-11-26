"""Coordinate index building and expose the existing RTL query API.

Start reading here: build() lists the analysis stages in execution order.
SQL lives in storage/repository.py; AST analysis lives in the three indexers.
"""
from logger import logger

from rtl_trace.loading.ast_store import AstObject
from rtl_trace.storage.repository import RtlRepository
from rtl_trace.storage.schema import SEMANTIC_VERSION
from rtl_trace.indexing.hierarchy_index import HierarchyIndexer
from rtl_trace.indexing.signal_index import SignalIndexer
from rtl_trace.indexing.dependency_index import DependencyIndexer


class SemanticIndex:
    """Build semantic records once, then answer queries without rescanning JSON."""

    VERSION = SEMANTIC_VERSION

    def __init__(self, ast_index):
        if not hasattr(ast_index, "store"):
            raise ValueError("Semantic indexing requires AstIndex.from_file()")
        self.ast = ast_index
        self.store = ast_index.store
        self.db = self.store.connection
        self.repository = RtlRepository(self.db)

    def build(self):
        """Reuse a completed cache or publish all analysis stages atomically."""
        self.repository.prepare_metadata()
        if self.repository.has_semantic_version(self.VERSION):
            self.cache_reused = True
            return self

        self.cache_reused = False
        logger.info('Building RTL semantic SQLite indexes...')
        self.db.commit()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.create_tables()
            # Traversing scopes also registers declarations, ports and blocks.
            HierarchyIndexer(self).build()
            SignalIndexer(self).resolve_ports()
            DependencyIndexer(self).build()
            self.repository.mark_build_complete(self.VERSION)
        return self

    def create_tables(self):
        self.repository.reset_tables()

    def node(self, node_id):
        """Get a lazy view of a raw AST object, without loading its subtree."""
        return AstObject(self.store, node_id)

    def resolve(self, instance, reference, node):
        return SignalIndexer(self).resolve_reference(instance, reference, node)

    # Explicit forwarding preserves the public API and keeps SQL in one place.
    def issue(self, instance, node, message):
        self.repository.issue(instance, node, message)

    def record_occurrence(self, signal_id, node, role=None):
        self.repository.record_occurrence(signal_id, node, role)

    def uses(self, signal_id):
        return self.repository.uses(signal_id)

    def occurrence_role(self, signal_id, line, column):
        return self.repository.occurrence_role(signal_id, line, column)

    def source_occurrences(self, line):
        return self.repository.source_occurrences(line)

    def occurrences_between(self, signal_id, first_line, last_line):
        return self.repository.occurrences_between(signal_id, first_line, last_line)

    def get_instance(self, path):
        return self.repository.get_instance(path)

    def instances(self, parent=None):
        return self.repository.instances(parent)

    def matching_instances(self, module):
        return self.repository.matching_instances(module)

    def find_signal(self, instance_path, name, *, scope=None):
        return self.repository.find_signal(instance_path, name, scope=scope)

    def signal(self, signal_id):
        return self.repository.signal(signal_id)

    def dependencies(self, signal_id, direction="backward"):
        return self.repository.dependencies(signal_id, direction)

    def assignment(self, assignment_id):
        return self.repository.assignment(assignment_id)

    def accesses(self, assignment_id):
        return self.repository.accesses(assignment_id)

    def assignments_for(self, signal_id, role="write"):
        return self.repository.assignments_for(signal_id, role)

    def issues(self):
        return self.repository.issues()

    def summary(self):
        return self.repository.summary()
