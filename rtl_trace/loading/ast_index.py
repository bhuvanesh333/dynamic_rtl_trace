"""Load a Slang AST and index its top-level design instances."""
from collections.abc import Mapping, Sequence
from pathlib import Path

import ijson

from rtl_trace.indexing.semantic_index import SemanticIndex
from rtl_trace.loading.ast_store import AstStore


class AstIndex:
    """Own the AST document and references to its top-level instance nodes."""

    def __init__(self, document):
        if not isinstance(document, Mapping):
            raise ValueError("Slang AST must be a JSON object")

        # Current Slang exports wrap the root in 'design'. Older dumps may
        # contain the Root directly. Preserve either document without copying.
        root = document.get("design", document)
        if not isinstance(root, Mapping) or root.get("kind") != "Root":
            raise ValueError("Slang AST must contain a design root with kind 'Root'")

        self.document = document
        self.root = root
        self.top_instances = {}
        self.collect_top_instances()

    def collect_top_instances(self):
        """Collect direct Instance members without descending into their bodies."""
        members = self.root.get("members", [])
        if not isinstance(members, Sequence) or isinstance(members, (str, bytes)):
            raise ValueError("Slang AST root members must be a list")

        instances = {}
        for node in members:
            if not isinstance(node, Mapping):
                raise ValueError("Slang AST root members must be JSON objects")
            # Compilation units and packages are not elaborated instances.
            if node.get("kind") != "Instance":
                continue
            name = node.get("name")
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Top-level instance must have a nonempty name")
            if name in instances:
                raise ValueError(f"Duplicate top-level instance name: {name}")
            # Keep the original AST node; do not copy large instance bodies.
            instances[name] = node

        self.top_instances = instances

    @classmethod
    def from_file(cls, ast_path, *, cache_dir=None, rebuild=False):
        """Stream JSON into a reusable disk cache (rebuild=True overwrites it) and index lazy node views."""
        store = AstStore(ast_path, cache_dir=cache_dir, rebuild=rebuild)
        try:
            index = cls(store.document)
        except Exception:
            store.close()
            raise
        index.store = store
        return index

    @staticmethod
    def validate_file(ast_path):
        """Validate all JSON events and the design root without constructing nodes."""
        path = Path(ast_path).resolve()
        root_kind = design_kind = None
        has_design = False
        first = True
        try:
            with path.open("rb") as stream:
                for prefix, event, value in ijson.parse(stream):
                    if first:
                        if event != "start_map":
                            raise ValueError("Slang AST must be a JSON object")
                        first = False
                    if prefix == "" and event == "map_key" and value == "design":
                        has_design = True
                    if prefix == "design" and event not in ("start_map", "map_key", "end_map"):
                        raise ValueError("Slang AST design must be a JSON object")
                    if prefix == "kind" and event == "string":
                        root_kind = value
                    if prefix == "design.kind" and event == "string":
                        design_kind = value
        except ijson.JSONError as exc:
            raise ValueError(f"Invalid AST JSON in {path}: {exc}") from exc
        if (design_kind if has_design else root_kind) != "Root":
            raise ValueError(f"Slang AST in {path} must contain a design root with kind 'Root'")

    def close(self):
        """Release SQLite resources; keep the persistent cache for later runs."""
        store = getattr(self, "store", None)
        if store is not None:
            store.close()

    def build_semantic_index(self)->SemanticIndex:
        """Build or reopen the disk-backed hierarchy and RTL dependency records."""
        from rtl_trace.indexing.semantic_index import SemanticIndex
        return SemanticIndex(self).build()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
