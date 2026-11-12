"""Disk-backed semantic schema, build coordination and lookup APIs."""
import json
from logger import logger

from rtl_trace.loading.ast_store import AstObject
from rtl_trace.models import DependencyInfo, InstanceInfo, SignalInfo, SourceLocation, source_location
from rtl_trace.indexing.helpers import symbol_id
from rtl_trace.indexing.hierarchy_index import HierarchyIndexer
from rtl_trace.indexing.signal_index import SignalIndexer
from rtl_trace.indexing.dependency_index import DependencyIndexer


class SemanticIndex:
    """Own compact derived records; all original AST bodies remain disk-backed."""

    VERSION = 7

    def __init__(self, ast_index):
        if not hasattr(ast_index, "store"):
            raise ValueError("Semantic indexing requires AstIndex.from_file()")
        self.ast = ast_index
        self.store = ast_index.store
        self.db = self.store.connection

    def build(self):
        """Publish semantic tables transactionally and reuse completed indexes."""
        self.db.execute("CREATE TABLE IF NOT EXISTS rtl_meta (version INTEGER)")
        if self.db.execute("SELECT version FROM rtl_meta").fetchone() == (self.VERSION,):
            self.cache_reused = True
            return self
        self.cache_reused = False
        logger.info('Building RTL semantic SQLite indexes...')
        self.db.commit()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.create_tables()
            HierarchyIndexer(self).build()
            SignalIndexer(self).resolve_ports()
            DependencyIndexer(self).build()
            self.db.execute("INSERT INTO rtl_meta VALUES (?)", (self.VERSION,))
        return self

    def create_tables(self):
        schemas = {
            "bodies": "addr TEXT PRIMARY KEY, node INTEGER",
            "instances": "path TEXT PRIMARY KEY, parent TEXT, module TEXT, node INTEGER, body INTEGER, scope TEXT",
            "signals": "id INTEGER PRIMARY KEY, instance TEXT, scope TEXT, name TEXT, addr TEXT, type TEXT, direction TEXT, source TEXT, node INTEGER, UNIQUE(instance,scope,name)",
            "aliases": "instance TEXT, addr TEXT, signal INTEGER, PRIMARY KEY(instance,addr)",
            "ports": "instance TEXT, name TEXT, addr TEXT, internal TEXT, direction TEXT, node INTEGER, PRIMARY KEY(instance,name)",
            "blocks": "node INTEGER, instance TEXT, scope TEXT, kind TEXT",
            "assignments": "id INTEGER PRIMARY KEY, instance TEXT, node INTEGER, kind TEXT, nonblocking INTEGER, source TEXT",
            "access": "assignment INTEGER, signal INTEGER, role TEXT, PRIMARY KEY(assignment,signal,role)",
            "edges": "source INTEGER, target INTEGER, role TEXT, assignment INTEGER, PRIMARY KEY(source,target,role,assignment)",
            "issues": "id INTEGER PRIMARY KEY, instance TEXT, node INTEGER, message TEXT",
            "occurrences": "signal INTEGER, node INTEGER, file TEXT, line INTEGER, col INTEGER, end_line INTEGER, end_col INTEGER, role TEXT, PRIMARY KEY(signal,node)",
        }
        self.db.execute("DELETE FROM rtl_meta")
        for name, schema in schemas.items():
            self.db.execute(f"DROP TABLE IF EXISTS rtl_{name}")
            self.db.execute(f"CREATE TABLE rtl_{name} ({schema})")
        self.db.execute("CREATE INDEX rtl_parent ON rtl_instances(parent)")
        self.db.execute("CREATE INDEX rtl_signal_lookup ON rtl_signals(instance,name)")
        self.db.execute("CREATE INDEX rtl_symbol_lookup ON rtl_aliases(addr)")
        self.db.execute("CREATE INDEX rtl_drivers ON rtl_edges(target)")
        self.db.execute("CREATE INDEX rtl_loads ON rtl_edges(source)")
        self.db.execute("CREATE INDEX rtl_source_lines ON rtl_occurrences(line,end_line)")
        # Slang writes repeated elaborated bodies as address references. Index
        # those addresses on disk instead of copying bodies for each instance.
        for node_id, addr in self.db.execute(
                "SELECT k.parent,a.value FROM nodes k JOIN nodes a ON a.parent=k.parent AND a.name='addr' "
                "WHERE k.name='kind' AND k.value='\"InstanceBody\"'"):
            self.db.execute("INSERT OR IGNORE INTO rtl_bodies VALUES (?,?)", (str(json.loads(addr)), node_id))

    def node(self, node_id):
        return AstObject(self.store, node_id)

    def issue(self, instance, node, message):
        self.db.execute("INSERT INTO rtl_issues(instance,node,message) VALUES (?,?,?)",
                        (instance, getattr(node, "node_id", None), message))

    def record_occurrence(self, signal_id, node, role=None):
        """Store a reference span; role is how it is used (data, control, event, ...)."""
        source = source_location(node)
        if source.file is not None and source.line is not None:
            self.db.execute("INSERT OR IGNORE INTO rtl_occurrences VALUES (?,?,?,?,?,?,?,?)",
                            (signal_id, node.node_id, source.file, source.line, source.column,
                             source.end_line or source.line, source.end_column, role))

    def uses(self, signal_id):
        """Return (file, line, col, role) of every place the signal is read."""
        return self.db.execute(
            "SELECT file,line,col,role FROM rtl_occurrences "
            "WHERE signal=? AND role IS NOT NULL AND role!='write' ORDER BY file,line,col", (signal_id,)).fetchall()

    def occurrence_role(self, signal_id, line, column):
        """Role of the reference of this signal covering line:column (None for declarations)."""
        for role, start, col, end, end_col in self.db.execute(
                "SELECT role,line,col,end_line,end_col FROM rtl_occurrences "
                "WHERE signal=? AND line<=? AND end_line>=?", (signal_id, line, line)):
            if line == start and col is not None and column < col:
                continue
            if line == end and end_col is not None and column >= end_col:
                continue
            if role:
                return role
        return None

    def source_occurrences(self, line):
        """Yield declaration/reference spans covering a one-based source line."""
        for row in self.db.execute(
                "SELECT signal,node,file,line,col,end_line,end_col FROM rtl_occurrences "
                "WHERE line<=? AND end_line>=? ORDER BY signal,node", (line, line)):
            yield row

    def occurrences_between(self, signal_id, first_line, last_line):
        """Return (file, line, col) of a signal's references inside a line range."""
        return self.db.execute(
            "SELECT file,line,col FROM rtl_occurrences WHERE signal=? AND line>=? AND line<=? ORDER BY line,col",
            (signal_id, first_line, last_line)).fetchall()

    def get_instance(self, path):
        row = self.db.execute("SELECT path,parent,module,node FROM rtl_instances WHERE path=?", (path,)).fetchone()
        if row is None:
            raise ValueError(f"Instance not found: {path}")
        return InstanceInfo(*row)

    def instances(self, parent=None):
        """Yield direct children; None selects top-level instances."""
        for row in self.db.execute(
                "SELECT path,parent,module,node FROM rtl_instances WHERE parent IS ? ORDER BY path", (parent,)):
            yield InstanceInfo(*row)

    def matching_instances(self, module):
        """Prefer an exact instance path; otherwise match the RTL module name."""
        row = self.db.execute("SELECT path,parent,module,node FROM rtl_instances WHERE path=?", (module,)).fetchone()
        if row is not None:
            yield InstanceInfo(*row)
            return
        for row in self.db.execute("SELECT path,parent,module,node FROM rtl_instances WHERE module=? ORDER BY path", (module,)):
            yield InstanceInfo(*row)

    def find_signal(self, instance_path, name, *, scope=None):
        query = "SELECT id FROM rtl_signals WHERE instance=? AND name=?"
        values = [instance_path, name]
        if scope is not None:
            query += " AND scope=?"
            values.append(scope)
        rows = self.db.execute(query + " LIMIT 2", values).fetchall()
        if not rows and scope is None:
            rows = self.db.execute(
                "SELECT a.signal FROM rtl_ports p JOIN rtl_aliases a ON a.instance=p.instance AND a.addr=p.internal "
                "WHERE p.instance=? AND p.name=?", (instance_path, name)).fetchall()
        if not rows:
            raise ValueError(f"Signal not found: {instance_path}.{name}")
        if len(rows) > 1:
            raise ValueError(f"Ambiguous signal {instance_path}.{name}; specify scope")
        return self.signal(rows[0][0])

    def signal(self, signal_id):
        row = self.db.execute(
            "SELECT id,instance,scope,name,addr,type,direction,source,node FROM rtl_signals WHERE id=?",
            (signal_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f"Signal ID not found: {signal_id}")
        return SignalInfo(*row[:7], SourceLocation(**json.loads(row[7])), row[8])

    def resolve(self, instance, reference, node):
        addr = symbol_id(reference)
        if node.get("kind") == "HierarchicalValue" and addr is not None:
            rows = self.db.execute("SELECT DISTINCT signal FROM rtl_aliases WHERE addr=? LIMIT 2", (addr,)).fetchall()
            if len(rows) == 1:
                return rows[0][0]
            self.issue(instance, node, f"Ambiguous or unresolved hierarchical reference: {reference}")
            return None
        # Resolve in the owning instance and its ancestors, never another sibling
        # with an identical cached body/declaration address.
        path = instance
        while path is not None and addr is not None:
            row = self.db.execute("SELECT signal FROM rtl_aliases WHERE instance=? AND addr=?", (path, addr)).fetchone()
            if row:
                return row[0]
            row = self.db.execute("SELECT parent FROM rtl_instances WHERE path=?", (path,)).fetchone()
            path = row[0] if row else None
        self.issue(instance, node, f"Unresolved symbol reference: {reference}")
        return None

    def dependencies(self, signal_id, direction="backward"):
        if direction not in ("forward", "backward"):
            raise ValueError("Direction must be forward or backward")
        column = "target" if direction == "backward" else "source"
        for row in self.db.execute(
                f"SELECT source,target,role,assignment FROM rtl_edges WHERE {column}=? ORDER BY assignment,role,source,target",
                (signal_id,)):
            yield DependencyInfo(*row)

    def assignment(self, assignment_id):
        row = self.db.execute("SELECT instance,node,kind,nonblocking,source FROM rtl_assignments WHERE id=?", (assignment_id,)).fetchone()
        if row is None:
            raise ValueError(f"Assignment not found: {assignment_id}")
        return dict(id=assignment_id, instance=row[0], ast_node_id=row[1], kind=row[2],
                    nonblocking=bool(row[3]), source=SourceLocation(**json.loads(row[4])))

    def accesses(self, assignment_id):
        return self.db.execute("SELECT signal,role FROM rtl_access WHERE assignment=? ORDER BY role,signal", (assignment_id,)).fetchall()

    def assignments_for(self, signal_id, role="write"):
        """Include constant assignments, which need not have a signal dependency."""
        for assignment_id, in self.db.execute(
                "SELECT assignment FROM rtl_access WHERE signal=? AND role=? ORDER BY assignment", (signal_id, role)):
            yield self.assignment(assignment_id)

    def issues(self):
        for instance, node, message in self.db.execute("SELECT instance,node,message FROM rtl_issues ORDER BY id"):
            yield dict(instance=instance, ast_node_id=node, message=message)

    def summary(self):
        """Return counts without loading the indexed records."""
        return {name: self.db.execute(f"SELECT count(*) FROM rtl_{name}").fetchone()[0]
                for name in ("instances", "signals", "ports", "assignments", "edges", "issues")}


