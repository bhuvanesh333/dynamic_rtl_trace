"""Stream AST JSON into SQLite and expose containers without loading subtrees."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import ijson
from logger import logger


@dataclass
class JsonContainerFrame:
    """An open JSON container and the name/index of its next child."""

    node_id: int
    kind: str
    property_name: str | None = None
    next_array_index: int = 0

    def take_child_name(self):
        if self.kind == "object":
            return self.property_name
        name = str(self.next_array_index)
        self.next_array_index += 1
        return name


class AstObject(Mapping):
    """Dictionary-like view; each child is fetched only when requested."""

    def __init__(self, store, node_id):
        self.store, self.node_id = store, node_id

    def __getitem__(self, key):
        row = self.store.connection.execute(
            "SELECT id, kind, value FROM nodes WHERE parent=? AND name=? ORDER BY id DESC LIMIT 1",
            (self.node_id, key),
        ).fetchone()
        if row is None:
            raise KeyError(key)
        return self.store.decode(row)

    def __iter__(self):
        for row in self.store.connection.execute(
                "SELECT name FROM nodes WHERE parent=? ORDER BY id", (self.node_id,)):
            yield row[0]

    def __len__(self):
        return self.store.child_count(self.node_id)


class AstArray(Sequence):
    """Array view that never materializes its elements together."""

    def __init__(self, store, node_id):
        self.store, self.node_id = store, node_id

    def __len__(self):
        return self.store.child_count(self.node_id)

    def __getitem__(self, position):
        if isinstance(position, slice):
            raise TypeError("AST array slicing would materialize data; iterate instead")
        if position < 0:
            position += len(self)
        row = self.store.connection.execute(
            "SELECT id, kind, value FROM nodes WHERE parent=? AND name=?",
            (self.node_id, str(position)),
        ).fetchone()
        if row is None:
            raise IndexError(position)
        return self.store.decode(row)

    def __iter__(self):
        for row in self.store.connection.execute(
                "SELECT id, kind, value FROM nodes WHERE parent=? ORDER BY id", (self.node_id,)):
            yield self.store.decode(row)


class AstStore:
    """Persistent AST event cache with a bounded SQLite page cache.

    Import memory is bounded by parser buffers, nesting depth and individual
    scalar size, rather than the size of a top-level instance body.
    """

    VERSION = 1

    def __init__(self, ast_path, *, cache_dir=None, rebuild=False):
        """Reuse <ast name>.sqlite when it matches the JSON; otherwise overwrite it.

        rebuild=True always re-imports, replacing the previous cache file.
        """
        path = Path(ast_path).resolve()
        signature = self.signature(path)
        directory = Path(cache_dir) if cache_dir is not None else path.parent / ".ijson_cache"
        directory.mkdir(parents=True, exist_ok=True)
        self.cache_path = directory / f"{path.stem}.sqlite"
        self.cache_reused = not rebuild and self.cache_matches(self.cache_path, signature)
        if not self.cache_reused:
            logger.info('Importing AST into SQLite: %s', path)
            with TemporaryDirectory(prefix="ast_build_", dir=directory) as temporary:
                candidate = Path(temporary) / "ast.sqlite"
                self.connection = self.connect(candidate)
                try:
                    self.import_json(path)
                    if self.signature(path) != signature:
                        raise RuntimeError("AST changed during import; retry with a stable file")
                    self.connection.execute("CREATE TABLE ast_meta (signature TEXT)")
                    self.connection.execute("INSERT INTO ast_meta VALUES (?)", (signature,))
                    self.connection.commit()
                finally:
                    self.connection.close()
                candidate.replace(self.cache_path)
        self.connection = self.connect(self.cache_path)
        row = self.connection.execute("SELECT id, kind, value FROM nodes WHERE id=1").fetchone()
        self.document = self.decode(row)

    @classmethod
    def signature(cls, path):
        stat = path.stat()
        return json.dumps([cls.VERSION, str(path), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns])

    @staticmethod
    def cache_matches(cache_path, signature):
        """True when the cache file exists and was built from this exact JSON."""
        if not cache_path.is_file():
            return False
        connection = None
        try:
            connection = sqlite3.connect(cache_path)
            row = connection.execute("SELECT signature FROM ast_meta").fetchone()
        except sqlite3.Error:
            return False
        finally:
            if connection is not None:
                connection.close()
        return row == (signature,)

    @staticmethod
    def connect(path):
        connection = sqlite3.connect(path)
        connection.execute("PRAGMA cache_size=-8192")
        connection.execute("PRAGMA temp_store=FILE")
        return connection

    def import_json(self, path):
        """Turn JSON events into rows, keeping only open containers in memory.

        Example: {"design": {"kind": "Root"}} produces an object row,
        its child object named "design", and a scalar child named "kind".
        """
        self.connection.execute(
            "CREATE TABLE nodes (id INTEGER PRIMARY KEY, parent INTEGER, name TEXT, kind TEXT, value TEXT)")
        container_stack = []
        next_node_id = 0
        pending_rows = []

        try:
            with path.open("rb") as stream:
                for event, value in ijson.basic_parse(stream):
                    if event == "map_key":
                        container_stack[-1].property_name = value
                        continue
                    if event in ("end_map", "end_array"):
                        container_stack.pop()
                        continue

                    # Objects, arrays and scalar values each get their own row.
                    next_node_id += 1
                    parent_id = None
                    child_name = None
                    if container_stack:
                        parent = container_stack[-1]
                        parent_id = parent.node_id
                        child_name = parent.take_child_name()

                    storage_kind = {"start_map": "object", "start_array": "array"}.get(event, "scalar")
                    encoded_value = self.encode_scalar(event, value) if storage_kind == "scalar" else None
                    pending_rows.append((next_node_id, parent_id, child_name, storage_kind, encoded_value))

                    if storage_kind in ("object", "array"):
                        container_stack.append(JsonContainerFrame(next_node_id, storage_kind))
                    if len(pending_rows) >= 4096:
                        self.insert_rows(pending_rows)
                        pending_rows.clear()

            self.insert_rows(pending_rows)
            self.connection.execute("CREATE INDEX children ON nodes(parent, name)")
            self.connection.commit()
        except ijson.JSONError as exc:
            raise ValueError(f"Invalid AST JSON in {path}: {exc}") from exc

    @staticmethod
    def encode_scalar(event, value):
        # ijson may return Decimal for a number; preserve its numeric JSON text.
        if event == "number":
            return str(value)
        return json.dumps(value, ensure_ascii=False)

    def insert_rows(self, rows):
        self.connection.executemany("INSERT INTO nodes VALUES (?,?,?,?,?)", rows)

    def decode(self, row):
        if row is None:
            raise ValueError("AST JSON is empty")
        node_id, kind, value = row
        if kind == "object":
            return AstObject(self, node_id)
        if kind == "array":
            return AstArray(self, node_id)
        return json.loads(value)

    def child_count(self, node_id):
        return self.connection.execute(
            "SELECT count(*) FROM nodes WHERE parent=?", (node_id,)).fetchone()[0]

    def close(self):
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
