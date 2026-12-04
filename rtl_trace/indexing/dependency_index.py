"""Extract assignment reads/writes, then connect reads to written signals.

For q <= a inside an enable branch and clocked block:
    q is a write, a is data, enable is control, and clk is an event.
This is structural whole-signal analysis, not RTL simulation.
"""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from rtl_trace.indexing.helpers import children
from rtl_trace.models import source_location


@dataclass
class ReferenceFrame:
    """Expressions still to inspect, and the role assigned to their references."""

    remaining_nodes: Iterator
    role: str


@dataclass(frozen=True)
class GuardExpression:
    """A surrounding condition or timing expression affecting an assignment."""

    expression: object
    role: str


@dataclass
class StatementFrame:
    """Paused statement traversal with guards belonging only to this subtree."""

    remaining_nodes: Iterator
    guards: tuple[GuardExpression, ...]


class DependencyIndexer:
    def __init__(self, index):
        self.index = index
        self.repository = index.repository

    def references(self, node, instance, role="data"):
        """Yield (signal ID, role) for signal references inside an expression."""
        stack = [ReferenceFrame(iter([node]), role)]
        while stack:
            frame = stack[-1]
            try:
                current = next(frame.remaining_nodes)
            except StopIteration:
                stack.pop()
                continue

            if isinstance(current, Mapping):
                kind = current.get("kind")
                if kind in ("NamedValue", "HierarchicalValue"):
                    if current.get("constant") is not None:
                        continue
                    signal_id = self.index.resolve(instance, current.get("symbol"), current)
                    if signal_id is not None:
                        self.index.record_occurrence(signal_id, current, frame.role)
                        yield signal_id, frame.role
                    continue
                if kind == "ConditionalOp":
                    # Stack is last-in-first-out: visit condition, left, right.
                    stack.append(ReferenceFrame(iter([current.get("right")]), frame.role))
                    stack.append(ReferenceFrame(iter([current.get("left")]), frame.role))
                    stack.append(ReferenceFrame(iter([current.get("conditions", [])]), "control"))
                    continue
                if kind in ("ElementSelect", "RangeSelect"):
                    # The selected value supplies data (or the surrounding
                    # guard role); its indices choose which part is used.
                    selectors = ([current.get("selector")] if kind == "ElementSelect"
                                 else [current.get("left"), current.get("right")])
                    stack.append(ReferenceFrame(iter(selectors), "selection"))
                    stack.append(ReferenceFrame(iter([current.get("value")]), frame.role))
                    continue
                if kind in ("Call", "Assignment", "Invalid"):
                    self.index.issue(instance, current, f"Expression semantics incomplete: {kind}")

            stack.append(ReferenceFrame(iter(children(current)), frame.role))

    def targets(self, node, instance):
        """Yield written signals; selections identify their underlying signal."""
        if not isinstance(node, Mapping):
            return
        kind = node.get("kind")
        if kind in ("NamedValue", "HierarchicalValue"):
            signal_id = self.index.resolve(instance, node.get("symbol"), node)
            if signal_id is not None:
                self.index.record_occurrence(signal_id, node, "write")
                yield signal_id
        elif kind in ("ElementSelect", "RangeSelect", "MemberAccess", "Conversion"):
            yield from self.targets(node.get("value", node.get("operand")), instance)
        elif kind == "Concatenation":
            for operand in node.get("operands", []):
                yield from self.targets(operand, instance)
        else:
            self.index.issue(instance, node, f"Unsupported assignment target: {kind}")

    def add_assignment(self, instance, node, writes, reads, kind="assignment"):
        """Save accesses before deriving edges, including writes of constants."""
        assignment_id = self.repository.add_assignment(
            instance, node.node_id, kind, node.get("isNonBlocking", False), source_location(node))
        for signal_id in writes:
            self.repository.add_access(assignment_id, signal_id, "write")
        for signal_id, role in reads:
            self.repository.add_access(assignment_id, signal_id, role)
        self.repository.connect_assignment_accesses(assignment_id)

    def build(self):
        self.collect_block_assignments()
        self.port_connections()

    def collect_block_assignments(self):
        for node_id, instance, kind in self.repository.blocks():
            block = self.index.node(node_id)
            statement = block.get("assignment") if kind == "ContinuousAssign" else block.get("body")
            self.walk(statement, instance)

    def walk(self, node, instance):
        """Carry conditions/events down to assignments without leaking to siblings."""
        stack = [StatementFrame(iter([node]), guards=())]
        while stack:
            frame = stack[-1]
            try:
                current = next(frame.remaining_nodes)
            except StopIteration:
                stack.pop()
                continue

            guards = frame.guards
            if not isinstance(current, Mapping):
                stack.append(StatementFrame(iter(children(current)), guards))
                continue

            kind = current.get("kind")
            if kind == "Assignment":
                self.collect_assignment(current, instance, guards)
                continue
            if kind == "Conditional":
                guards += (GuardExpression(current.get("conditions", []), "control"),)
            elif kind == "Timed":
                guards += (GuardExpression(current.get("timing"), "event"),)
            elif kind in ("Case", "ForLoop", "WhileLoop", "RepeatLoop", "Call"):
                self.index.issue(instance, current, f"Procedural semantics incomplete: {kind}")

            stack.append(StatementFrame(iter(children(current)), guards))

    def collect_assignment(self, node, instance, guards):
        """Split a statement into its targets and each category of reads."""
        writes = self.targets(node.get("left"), instance)
        reads = self.assignment_reads(node, instance, guards)
        self.add_assignment(instance, node, writes, reads)

    def assignment_reads(self, node, instance, guards):
        yield from self.references(node.get("right"), instance, "data")
        for guard in guards:
            yield from self.references(guard.expression, instance, guard.role)

        left = node.get("left")
        # Compound assignments such as q += a also read q's previous value.
        if node.get("op"):
            yield from self.references(left, instance, "data")
        if isinstance(left, Mapping) and left.get("kind") in ("ElementSelect", "RangeSelect"):
            for key in ("selector", "left", "right"):
                yield from self.references(left.get(key), instance, "selection")

    def port_connections(self):
        """Represent parent/child wiring as structural assignment records."""
        for path, parent, node_id in self.repository.instance_nodes(children_only=True):
            for connection in self.index.node(node_id).get("connections", []):
                port = connection.get("port")
                expression = connection.get("expr")
                if not isinstance(port, Mapping) or expression is None:
                    continue
                internal = self.index.resolve(path, port.get("internalSymbol"), port)
                if internal is None:
                    continue
                direction = port.get("direction")
                if direction == "In":
                    self.connect_input_port(parent, expression, internal)
                elif direction == "Out":
                    self.connect_output_port(parent, expression, internal)
                else:
                    self.index.issue(path, connection, f"Port direction not yet supported: {direction}")

    def connect_input_port(self, parent, expression, child_signal):
        reads = self.references(expression, parent)
        self.add_assignment(parent, expression, [child_signal], reads, "port_input")

    def connect_output_port(self, parent, expression, child_signal):
        # Output ASTs can contain an Assignment with an EmptyArgument RHS.
        # The actual source is the child port's internal signal.
        target = expression.get("left") if expression.get("kind") == "Assignment" else expression
        writes = self.targets(target, parent)
        self.add_assignment(parent, expression, writes, [(child_signal, "data")], "port_output")
