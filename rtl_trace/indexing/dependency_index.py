"""Conservative whole-signal assignment reads, writes and dependencies."""
from collections.abc import Mapping
from dataclasses import asdict
import json

from rtl_trace.indexing.helpers import children, with_context
from rtl_trace.models import source_location


class DependencyIndexer:
    """Conservative whole-symbol reads/writes; control and timing stay separate."""

    def __init__(self, index):
        self.index = index

    def references(self, node, instance, role="data"):
        frames = [iter([(node, role)])]
        while frames:
            item = next(frames[-1], None)
            if item is None:
                frames.pop()
                continue
            current, current_role = item
            if isinstance(current, Mapping):
                kind = current.get("kind")
                if kind in ("NamedValue", "HierarchicalValue"):
                    if current.get("constant") is not None:
                        continue
                    signal = self.index.resolve(instance, current.get("symbol"), current)
                    if signal is not None:
                        self.index.record_occurrence(signal, current, current_role)
                        yield signal, current_role
                    continue
                if kind == "ConditionalOp":
                    frames.append(iter([(current.get("conditions", []), "control"),
                                        (current.get("left"), current_role), (current.get("right"), current_role)]))
                    continue
                if kind in ("Call", "Assignment", "Invalid"):
                    self.index.issue(instance, current, f"Expression semantics incomplete: {kind}")
            frames.append(iter(with_context(children(current), current_role)))

    def targets(self, node, instance):
        if not isinstance(node, Mapping):
            return
        kind = node.get("kind")
        if kind in ("NamedValue", "HierarchicalValue"):
            signal = self.index.resolve(instance, node.get("symbol"), node)
            if signal is not None:
                self.index.record_occurrence(signal, node, "write")
                yield signal
        elif kind in ("ElementSelect", "RangeSelect", "MemberAccess", "Conversion"):
            yield from self.targets(node.get("value", node.get("operand")), instance)
        elif kind == "Concatenation":
            for operand in node.get("operands", []):
                yield from self.targets(operand, instance)
        else:
            self.index.issue(instance, node, f"Unsupported assignment target: {kind}")

    def add_assignment(self, instance, node, writes, reads, kind="assignment"):
        cursor = self.index.db.execute(
            "INSERT INTO rtl_assignments(instance,node,kind,nonblocking,source) VALUES (?,?,?,?,?)",
            (instance, node.node_id, kind, bool(node.get("isNonBlocking", False)),
             json.dumps(asdict(source_location(node)))))
        assignment = cursor.lastrowid
        for target in writes:
            self.index.db.execute("INSERT OR IGNORE INTO rtl_access VALUES (?,?,?)", (assignment, target, "write"))
        for source, role in reads:
            self.index.db.execute("INSERT OR IGNORE INTO rtl_access VALUES (?,?,?)", (assignment, source, role))
        self.index.db.execute(
            "INSERT OR IGNORE INTO rtl_edges SELECT r.signal,w.signal,r.role,r.assignment "
            "FROM rtl_access r JOIN rtl_access w ON r.assignment=w.assignment "
            "WHERE r.assignment=? AND w.role='write' AND r.role!='write'", (assignment,))

    def build(self):
        for node_id, instance, scope, kind in self.index.db.execute("SELECT * FROM rtl_blocks"):
            node = self.index.node(node_id)
            if kind == "ContinuousAssign":
                self.walk(node.get("assignment"), instance)
            else:
                self.walk(node.get("body"), instance)
        self.port_connections()

    def walk(self, node, instance):
        # Context holds only condition/timing AST references, not expanded subtrees.
        frames = [iter([(node, ())])]
        while frames:
            item = next(frames[-1], None)
            if item is None:
                frames.pop()
                continue
            current, context = item
            if not isinstance(current, Mapping):
                frames.append(iter(with_context(children(current), context)))
                continue
            kind = current.get("kind")
            if kind == "Assignment":
                left, right = current.get("left"), current.get("right")
                writes = self.targets(left, instance)
                def reads():
                    yield from self.references(right, instance)
                    for expression, role in context:
                        yield from self.references(expression, instance, role)
                    if current.get("op"):
                        yield from self.references(left, instance)
                    if isinstance(left, Mapping) and left.get("kind") in ("ElementSelect", "RangeSelect"):
                        for key in ("selector", "left", "right"):
                            yield from self.references(left.get(key), instance, "selection")
                self.add_assignment(instance, current, writes, reads())
                continue
            if kind == "Conditional":
                context += ((current.get("conditions", []), "control"),)
            elif kind == "Timed":
                context += ((current.get("timing"), "event"),)
            elif kind in ("Case", "ForLoop", "WhileLoop", "RepeatLoop", "Call", "ExpressionStatement"):
                if kind != "ExpressionStatement":
                    self.index.issue(instance, current, f"Procedural semantics incomplete: {kind}")
            frames.append(iter(with_context(children(current), context)))

    def port_connections(self):
        for path, parent, node_id in self.index.db.execute("SELECT path,parent,node FROM rtl_instances WHERE parent IS NOT NULL"):
            for connection in self.index.node(node_id).get("connections", []):
                port, expression = connection.get("port"), connection.get("expr")
                if not isinstance(port, Mapping) or expression is None:
                    continue
                internal = self.index.resolve(path, port.get("internalSymbol"), port)
                if internal is None:
                    continue
                direction = port.get("direction")
                if direction == "In":
                    self.add_assignment(parent, expression, [internal], self.references(expression, parent), "port_input")
                elif direction == "Out":
                    left = expression.get("left") if expression.get("kind") == "Assignment" else expression
                    self.add_assignment(parent, expression, self.targets(left, parent), [(internal, "data")], "port_output")
                else:
                    self.index.issue(path, connection, f"Port direction not yet supported: {direction}")
