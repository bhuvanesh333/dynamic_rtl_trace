"""Register signals, link ports to declarations, and resolve symbol references.

Slang gives a port and its internal declaration different addresses. Both must
resolve to one semantic signal, identified within its owning instance.
"""
from collections.abc import Mapping

from rtl_trace.indexing.helpers import symbol_id
from rtl_trace.models import source_location

PORT_DIRECTIONS = {"In": "input", "Out": "output", "InOut": "inout", "Ref": "ref"}


class SignalIndexer:
    def __init__(self, index):
        self.index = index
        self.repository = index.repository

    def add_signal(self, instance, scope, node):
        address = symbol_id(node.get("addr"))
        if address is None:
            self.index.issue(instance, node, "Declaration has no address")
            return

        type_name = node.get("type")
        if not isinstance(type_name, (str, type(None))):
            type_name = str(type_name.get("name", type_name.get("kind", "unknown")))

        signal_id = self.repository.add_signal(
            instance, scope, node.get("name"), address, type_name, source_location(node), node.node_id)
        self.repository.add_alias(instance, address, signal_id)
        self.index.record_occurrence(signal_id, node)
        if node.get("initializer") is not None:
            self.index.issue(instance, node, "Declaration initializer dependencies are not indexed")

    def add_port(self, instance, node):
        self.repository.add_port(
            instance, node.get("name"), symbol_id(node.get("addr")),
            symbol_id(node.get("internalSymbol")), PORT_DIRECTIONS.get(node.get("direction")), node.node_id)

    def resolve_ports(self):
        """Declarations now exist: bind port addresses and copy their directions."""
        for instance, name, address, internal, direction, node_id in self.repository.ports():
            signal_id = self.repository.signal_by_address(instance, internal)
            if signal_id is None:
                self.index.issue(instance, self.index.node(node_id), f"Port {name} has no indexed internal declaration")
                continue
            self.repository.add_alias(instance, address, signal_id, ignore_existing=True)
            self.repository.set_signal_direction(signal_id, direction)

        self.bind_connection_aliases()

    def bind_connection_aliases(self):
        """Shared bodies can have connection IDs different from their canonical IDs."""
        for instance, parent, node_id in self.repository.instance_nodes():
            for connection in self.index.node(node_id).get("connections", []):
                port = connection.get("port")
                if not isinstance(port, Mapping):
                    continue
                signal_id = self.repository.signal_for_port(instance, port.get("name"))
                if signal_id is None:
                    continue
                for reference in (port.get("addr"), port.get("internalSymbol")):
                    address = symbol_id(reference)
                    if address is not None:
                        self.repository.add_alias(instance, address, signal_id, ignore_existing=True)

    def resolve_reference(self, instance, reference, node):
        """Resolve locally, then in ancestors; never accidentally bind a sibling."""
        address = symbol_id(reference)
        if node.get("kind") == "HierarchicalValue" and address is not None:
            matches = self.repository.signals_with_address(address)
            if len(matches) == 1:
                return matches[0]
            self.index.issue(instance, node, f"Ambiguous or unresolved hierarchical reference: {reference}")
            return None

        current_instance = instance
        while current_instance is not None and address is not None:
            signal_id = self.repository.signal_by_address(current_instance, address)
            if signal_id is not None:
                return signal_id
            current_instance = self.repository.parent_instance(current_instance)

        self.index.issue(instance, node, f"Unresolved symbol reference: {reference}")
        return None
