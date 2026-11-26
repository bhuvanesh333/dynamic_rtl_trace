"""Named SQLite operations used by RTL analysis and public queries.

Indexers describe RTL meaning. This class owns SQL, row encoding and decoding.
Methods returning cursors/iterators stream results instead of loading all rows.
"""
from dataclasses import asdict
import json

from rtl_trace.models import DependencyInfo, InstanceInfo, SignalInfo, SourceLocation, source_location
from rtl_trace.storage.schema import create_tables


class RtlRepository:
    def __init__(self, connection):
        self.db = connection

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
        signal_id, instance, scope, name, address, type_name, direction, source_json, node_id = row
        return SignalInfo(
            id=signal_id, instance_path=instance, scope=scope, name=name,
            declaration_id=address, type=type_name, direction=direction,
            source=SourceLocation(**json.loads(source_json)), ast_node_id=node_id)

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
        instance, node_id, kind, nonblocking, source_json = row
        return dict(id=assignment_id, instance=instance, ast_node_id=node_id, kind=kind,
                    nonblocking=bool(nonblocking), source=SourceLocation(**json.loads(source_json)))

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

    def prepare_metadata(self):
        self.db.execute("CREATE TABLE IF NOT EXISTS rtl_meta (version INTEGER)")

    def has_semantic_version(self, version):
        return self.db.execute("SELECT version FROM rtl_meta").fetchone() == (version,)

    def reset_tables(self):
        create_tables(self.db)

    def mark_build_complete(self, version):
        self.db.execute("INSERT INTO rtl_meta VALUES (?)", (version,))

    def body_node_id(self, address):
        row = self.db.execute("SELECT node FROM rtl_bodies WHERE addr=?", (address,)).fetchone()
        return row[0] if row else None

    def add_instance(self, path, parent, module, node_id):
        self.db.execute("INSERT INTO rtl_instances(path,parent,module,node) VALUES (?,?,?,?)",
                        (path, parent, module, node_id))

    def instance_nodes(self, *, children_only=False):
        """Yield (path, parent, AST node ID) in insertion order."""
        query = "SELECT path,parent,node FROM rtl_instances"
        if children_only:
            query += " WHERE parent IS NOT NULL"
        return self.db.execute(query)

    def add_block(self, node_id, instance, kind):
        self.db.execute("INSERT INTO rtl_blocks(node,instance,kind) VALUES (?,?,?)", (node_id, instance, kind))

    def blocks(self):
        return self.db.execute("SELECT node,instance,kind FROM rtl_blocks")

    def add_signal(self, instance, scope, name, address, type_name, source, node_id):
        cursor = self.db.execute(
            "INSERT INTO rtl_signals(instance,scope,name,addr,type,source,node) VALUES (?,?,?,?,?,?,?)",
            (instance, scope, name, address, type_name, json.dumps(asdict(source)), node_id))
        return cursor.lastrowid

    def add_alias(self, instance, address, signal_id, *, ignore_existing=False):
        operation = "INSERT OR IGNORE" if ignore_existing else "INSERT"
        self.db.execute(f"{operation} INTO rtl_aliases VALUES (?,?,?)", (instance, address, signal_id))

    def signal_by_address(self, instance, address):
        row = self.db.execute("SELECT signal FROM rtl_aliases WHERE instance=? AND addr=?",
                              (instance, address)).fetchone()
        return row[0] if row else None

    def signals_with_address(self, address):
        """Two distinct matches are enough to detect ambiguity."""
        return [row[0] for row in self.db.execute(
            "SELECT DISTINCT signal FROM rtl_aliases WHERE addr=? LIMIT 2", (address,))]

    def parent_instance(self, instance):
        row = self.db.execute("SELECT parent FROM rtl_instances WHERE path=?", (instance,)).fetchone()
        return row[0] if row else None

    def add_port(self, instance, name, address, internal, direction, node_id):
        self.db.execute("INSERT INTO rtl_ports VALUES (?,?,?,?,?,?)",
                        (instance, name, address, internal, direction, node_id))

    def ports(self):
        return self.db.execute("SELECT instance,name,addr,internal,direction,node FROM rtl_ports")

    def signal_for_port(self, instance, name):
        row = self.db.execute(
            "SELECT a.signal FROM rtl_ports p JOIN rtl_aliases a ON a.instance=p.instance AND a.addr=p.internal "
            "WHERE p.instance=? AND p.name=?", (instance, name)).fetchone()
        return row[0] if row else None

    def set_signal_direction(self, signal_id, direction):
        self.db.execute("UPDATE rtl_signals SET direction=? WHERE id=?", (direction, signal_id))

    def add_assignment(self, instance, node_id, kind, nonblocking, source):
        cursor = self.db.execute(
            "INSERT INTO rtl_assignments(instance,node,kind,nonblocking,source) VALUES (?,?,?,?,?)",
            (instance, node_id, kind, bool(nonblocking), json.dumps(asdict(source))))
        return cursor.lastrowid

    def add_access(self, assignment_id, signal_id, role):
        self.db.execute("INSERT OR IGNORE INTO rtl_access VALUES (?,?,?)",
                        (assignment_id, signal_id, role))

    def connect_assignment_accesses(self, assignment_id):
        """Each read creates an edge to each write in the same assignment.

        Keep the read's role: data, control, event or selection. A literal-only
        assignment can have a write without any incoming signal edge.
        """
        self.db.execute(
            "INSERT OR IGNORE INTO rtl_edges SELECT r.signal,w.signal,r.role,r.assignment "
            "FROM rtl_access r JOIN rtl_access w ON r.assignment=w.assignment "
            "WHERE r.assignment=? AND w.role='write' AND r.role!='write'", (assignment_id,))
