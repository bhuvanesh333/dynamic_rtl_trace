"""Elaborated instance hierarchy, generated scopes and shared body traversal."""
from collections.abc import Mapping
import re

from rtl_trace.indexing.helpers import symbol_id, join_path
from rtl_trace.indexing.signal_index import SignalIndexer


class HierarchyIndexer:
    """Walk elaborated scopes with iterator frames, using memory proportional to depth."""

    def __init__(self, index):
        self.index = index
        self.signals = SignalIndexer(index)

    def build(self):
        frames = [(iter(self.index.ast.top_instances.values()), None, "")]
        while frames:
            iterator, instance, scope = frames[-1]
            node = next(iterator, None)
            if node is None:
                frames.pop()
                continue
            if not isinstance(node, Mapping):
                continue
            kind = node.get("kind")
            if kind == "Instance":
                path = join_path(scope, node.get("name", ""))
                body = node.get("body")
                if isinstance(body, str):
                    match = self.index.db.execute("SELECT node FROM rtl_bodies WHERE addr=?", (symbol_id(body),)).fetchone()
                    body = self.index.node(match[0]) if match else None
                if not isinstance(body, Mapping):
                    self.index.issue(instance, node, "Instance body missing or shared by reference; cannot index")
                    continue
                definition = body.get("definition", "")
                module = definition.split(" ", 1)[-1] if isinstance(definition, str) and definition else body.get("name")
                self.index.db.execute("INSERT INTO rtl_instances VALUES (?,?,?,?,?,?)",
                                      (path, instance, module, node.node_id, body.node_id, scope))
                frames.append((iter(body.get("members", [])), path, path))
            elif kind in ("GenerateBlock", "StatementBlock"):
                if node.get("isUninstantiated", False):
                    continue
                name = node.get("name") or f"genblk{node.get('constructIndex', node.node_id)}"
                frames.append((iter(node.get("members", [])), instance, join_path(scope, name)))
            elif kind == "GenerateBlockArray":
                frames.append((iter(self.generate_blocks(node)), instance, scope))
            elif kind == "InstanceArray":
                frames.append((iter(self.array_elements(node, instance)), instance, scope))
            elif kind in ("Net", "Variable"):
                self.signals.add_signal(instance, scope, node)
            elif kind == "Port":
                self.signals.add_port(instance, node)
            elif kind in ("ContinuousAssign", "ProceduralBlock"):
                self.index.db.execute("INSERT INTO rtl_blocks VALUES (?,?,?,?)", (node.node_id, instance, scope, kind))
            elif kind not in ("Parameter", "TypeAlias", "Genvar", "Import", "PackageImport"):
                self.index.issue(instance, node, f"Scope member not indexed: {kind}")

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
            # A lightweight overlay changes only the scope name, keeping lazy members.
            yield ScopeView(child, f"{node.get('name')}[{value}]")

    def array_elements(self, node, instance):
        # Slang exports unpacked array members in ascending numeric index order,
        # even for descending declarations. Nested arrays repeat this structure.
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
    def __init__(self, node, name):
        self.node, self.name, self.node_id = node, name, node.node_id

    def __getitem__(self, key):
        return self.name if key == "name" else self.node[key]

    def __iter__(self):
        return iter(self.node)

    def __len__(self):
        return len(self.node)


