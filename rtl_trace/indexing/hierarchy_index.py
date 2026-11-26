"""Find instance ownership and register the declarations inside each scope.

Example: top -> u_dff becomes the path top.u_dff. Signals encountered in
u_dff's body belong to that instance, even when another instance shares its AST.
"""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
import re

from rtl_trace.indexing.helpers import symbol_id, join_path
from rtl_trace.indexing.signal_index import SignalIndexer


@dataclass
class ScopeFrame:
    """A paused scope walk: where to resume and who owns its remaining nodes."""

    remaining_nodes: Iterator
    instance_path: str | None
    scope_path: str


class HierarchyIndexer:
    """Walk scopes without recursion; stack size follows hierarchy depth."""

    def __init__(self, index):
        self.index = index
        self.repository = index.repository
        self.signals = SignalIndexer(index)

    def build(self):
        top_nodes = iter(self.index.ast.top_instances.values())
        scope_stack = [ScopeFrame(top_nodes, instance_path=None, scope_path="")]

        while scope_stack:
            frame = scope_stack[-1]
            node = next(frame.remaining_nodes, None)
            if node is None:
                # This scope is done. Resume its parent's iterator.
                scope_stack.pop()
                continue
            if not isinstance(node, Mapping):
                continue

            kind = node.get("kind")
            instance = frame.instance_path
            scope = frame.scope_path

            if kind == "Instance":
                child_frame = self.enter_instance(node, instance, scope)
                if child_frame is not None:
                    scope_stack.append(child_frame)
            elif kind in ("GenerateBlock", "StatementBlock"):
                if not node.get("isUninstantiated", False):
                    name = node.get("name") or f"genblk{node.get('constructIndex', node.node_id)}"
                    scope_stack.append(ScopeFrame(
                        iter(node.get("members", [])), instance, join_path(scope, name)))
            elif kind == "GenerateBlockArray":
                scope_stack.append(ScopeFrame(iter(self.generate_blocks(node)), instance, scope))
            elif kind == "InstanceArray":
                scope_stack.append(ScopeFrame(iter(self.array_elements(node, instance)), instance, scope))
            elif kind in ("Net", "Variable"):
                self.signals.add_signal(instance, scope, node)
            elif kind == "Port":
                self.signals.add_port(instance, node)
            elif kind in ("ContinuousAssign", "ProceduralBlock"):
                # Save the block now; DependencyIndexer reads its statements later.
                self.repository.add_block(node.node_id, instance, kind)
            elif kind not in ("Parameter", "TypeAlias", "Genvar", "Import", "PackageImport"):
                self.index.issue(instance, node, f"Scope member not indexed: {kind}")

    def enter_instance(self, node, parent_instance, parent_scope):
        """Save one instance and return a frame for walking its body."""
        path = join_path(parent_scope, node.get("name", ""))
        body = self.instance_body(node)
        if not isinstance(body, Mapping):
            self.index.issue(parent_instance, node, "Instance body missing or shared by reference; cannot index")
            return None

        definition = body.get("definition", "")
        if isinstance(definition, str) and definition:
            module = definition.split(" ", 1)[-1]
        else:
            module = body.get("name")

        self.repository.add_instance(path, parent_instance, module, node.node_id)
        return ScopeFrame(iter(body.get("members", [])), path, path)

    def instance_body(self, node):
        """A body can be an inline object or a reference such as '123 leaf'."""
        body = node.get("body")
        if isinstance(body, str):
            node_id = self.repository.body_node_id(symbol_id(body))
            return self.index.node(node_id) if node_id is not None else None
        return body

    def generate_blocks(self, node):
        variable = str(node.get("loopVariable", "")).split(" ", 1)[-1]
        for child in node.get("members", []):
            if child.get("kind") != "GenerateBlock" or child.get("isUninstantiated", False):
                continue
            value = None
            for member in child.get("members", []):
                if member.get("kind") == "Parameter" and member.get("name") == variable:
                    value = member.get("value")
                    break
            if value is None or not re.fullmatch(r"-?\d+", str(value)):
                self.index.issue(None, child, "Generate iteration index unavailable; block not indexed")
                continue
            yield ScopeView(child, f"{node.get('name')}[{value}]")

    def array_elements(self, node, instance):
        # Slang exports array members in ascending numeric order, including for
        # descending declarations. Preserve those indices in instance paths.
        bounds = re.fullmatch(r"\[(-?\d+):(-?\d+)\]", str(node.get("range")))
        members = node.get("members", [])
        if not bounds:
            self.index.issue(instance, node, "Unsupported instance-array range")
            return
        low, high = sorted(map(int, bounds.groups()))
        if len(members) != high - low + 1:
            self.index.issue(instance, node, "Instance-array element count does not match range")
            return
        for position, child in enumerate(members):
            yield ScopeView(child, f"{node.get('name')}[{low + position}]")


class ScopeView(Mapping):
    """Override only a scope's name without copying the underlying AST body."""

    def __init__(self, node, name):
        self.node = node
        self.name = name
        self.node_id = node.node_id

    def __getitem__(self, key):
        return self.name if key == "name" else self.node[key]

    def __iter__(self):
        return iter(self.node)

    def __len__(self):
        return len(self.node)
