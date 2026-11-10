"""Signal declarations, ports and per-instance symbol aliases."""
from collections.abc import Mapping
from dataclasses import asdict
import json

from rtl_trace.indexing.helpers import symbol_id
from rtl_trace.models import source_location


class SignalIndexer:
    def __init__(self, index):
        self.index = index

    def add_signal(self, instance, scope, node):
        addr = symbol_id(node.get("addr"))
        if addr is None:
            self.index.issue(instance, node, "Declaration has no address")
            return
        type_value = node.get("type")
        if not isinstance(type_value, (str, type(None))):
            type_value = str(type_value.get("name", type_value.get("kind", "unknown")))
        cursor = self.index.db.execute(
            "INSERT INTO rtl_signals(instance,scope,name,addr,type,source,node) VALUES (?,?,?,?,?,?,?)",
            (instance, scope, node.get("name"), addr, type_value,
             json.dumps(asdict(source_location(node))), node.node_id))
        self.index.db.execute("INSERT INTO rtl_aliases VALUES (?,?,?)", (instance, addr, cursor.lastrowid))
        self.index.record_occurrence(cursor.lastrowid, node)
        if node.get("initializer") is not None:
            self.index.issue(instance, node, "Declaration initializer dependencies are not indexed")

    def add_port(self, instance, node):
        direction = {"In": "input", "Out": "output", "InOut": "inout", "Ref": "ref"}.get(node.get("direction"))
        self.index.db.execute("INSERT INTO rtl_ports VALUES (?,?,?,?,?,?)",
                              (instance, node.get("name"), symbol_id(node.get("addr")),
                               symbol_id(node.get("internalSymbol")), direction, node.node_id))

    def resolve_ports(self):
        for instance, name, addr, internal, direction, node_id in self.index.db.execute("SELECT * FROM rtl_ports"):
            row = self.index.db.execute("SELECT signal FROM rtl_aliases WHERE instance=? AND addr=?", (instance, internal)).fetchone()
            if row is None:
                self.index.issue(instance, self.index.node(node_id), f"Port {name} has no indexed internal declaration")
                continue
            self.index.db.execute("INSERT OR IGNORE INTO rtl_aliases VALUES (?,?,?)", (instance, addr, row[0]))
            self.index.db.execute("UPDATE rtl_signals SET direction=? WHERE id=?", (direction, row[0]))
        # A shared body uses canonical declaration IDs, while the instance's
        # connection records may carry distinct port/internal IDs. Bind both.
        for instance, node_id in self.index.db.execute("SELECT path,node FROM rtl_instances"):
            for connection in self.index.node(node_id).get("connections", []):
                port = connection.get("port")
                if not isinstance(port, Mapping):
                    continue
                row = self.index.db.execute(
                    "SELECT a.signal FROM rtl_ports p JOIN rtl_aliases a ON a.instance=p.instance AND a.addr=p.internal "
                    "WHERE p.instance=? AND p.name=?", (instance, port.get("name"))).fetchone()
                if row:
                    for reference in (port.get("addr"), port.get("internalSymbol")):
                        addr = symbol_id(reference)
                        if addr is not None:
                            self.index.db.execute("INSERT OR IGNORE INTO rtl_aliases VALUES (?,?,?)", (instance, addr, row[0]))


