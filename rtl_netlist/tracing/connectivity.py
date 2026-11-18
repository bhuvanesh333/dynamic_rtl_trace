"""Shared wire, cell, port and constant operations for both trace modes."""
from rtl_netlist.models import Cell, CellPin, Signal

LATCH_CELL_TYPES = {
    "$sr",
    "$dlatch",
    "$adlatch",
    "$dlatchsr",
}

SEQUENTIAL_CELL_TYPES = LATCH_CELL_TYPES | {
    "$ff",
    "$dff",
    "$dffe",
    "$dffsr",
    "$dffsre",
    "$adff",
    "$adffe",
    "$sdff",
    "$sdffe",
    "$sdffce",
    "$aldff",
    "$aldffe",
}

class Connectivity:
    def __init__(self, index):
        self.index = index

    @staticmethod
    def signal_names(module):
        return dict.fromkeys([*module.get("ports", {}), *module.get("netnames", {})])

    @staticmethod
    def signal_data(module, name):
        data = module.get("netnames", {}).get(name)
        return data if data is not None else module.get("ports", {})[name]

    @staticmethod
    def pin_directions(direction):
        return ("input", "output") if direction == "forward" else ("output", "input")

    @staticmethod
    def wire_indices(signal, selected_bits):
        prefix = f"{signal.hierarchy}:bit:"
        return {index: int(key[len(prefix):])
                for index, key in zip(signal.bit_indices, signal.bit_keys)
                if index in selected_bits and key.startswith(prefix)}

    @staticmethod
    def wires(signal):
        prefix = f"{signal.hierarchy}:bit:"
        return {int(key[len(prefix):]) for key in signal.bit_keys if key.startswith(prefix)}

    @staticmethod
    def literal_occurrences(signal):
        prefix = f"{signal.hierarchy}:const:"
        for index, key in zip(signal.bit_indices, signal.bit_keys):
            if key.startswith(prefix):
                yield index, key.rsplit(":", 1)[1], f"{signal.id}:bit:{index}"

    @staticmethod
    def port_links(source_bits, target_bits, source_wires):
        """Match raw port wires; this does not compute RTL bit dependency pairs."""
        for position, (source_wire, target_wire) in enumerate(zip(source_bits, target_bits)):
            if isinstance(source_wire, int) and source_wire in source_wires:
                yield position, source_wire, target_wire

    @staticmethod
    def indexed_port_links(source_bits, target_bits, source_wires):
        """Resolve matched port wires to every selected source index, including aliases."""
        indices_by_wire = {}
        for index, wire in source_wires.items():
            indices_by_wire.setdefault(wire, []).append(index)
        for position, source_wire, target_wire in Connectivity.port_links(
                source_bits, target_bits, indices_by_wire):
            for index in indices_by_wire[source_wire]:
                yield position, index, target_wire

    @staticmethod
    def connected_cells(module, wires, direction):
        if not wires:
            return
        entry, _ = Connectivity.pin_directions(direction)
        for name, data in module.get("cells", {}).items():
            directions = data.get("port_directions", {})
            connections = data.get("connections", {})
            pins = tuple(pin for pin, bits in connections.items()
                         if directions.get(pin) in {entry, "inout"}
                         and any(isinstance(wire, int) and wire in wires for wire in bits))
            if pins:
                yield name, data, pins

    def signal(self, graph, instance, name):
        return graph.model.signals.get(f"{instance}.{name}") or self.index.signal(instance, name)

    def signals_for_wires(self, graph, instance, module, wires):
        if not wires:
            return
        for name in self.signal_names(module):
            if any(isinstance(wire, int) and wire in wires
                   for wire in self.signal_data(module, name).get("bits", [])):
                yield self.signal(graph, instance, name)

    @staticmethod
    def map_to_indices(current, target, wire_pairs):
        prefix = f"{target.hierarchy}:bit:"
        return {(source_index, target_index)
                for source_index, target_wire in wire_pairs
                for target_index, key in zip(target.bit_indices, target.bit_keys)
                if key == f"{prefix}{target_wire}"
                and not (target.id == current.id and source_index == target_index)}

    @staticmethod
    def constant(current, value, context):
        return Signal(id=f"{context}:const:{value}", name=f"1'b{value}",
                      hierarchy=current.hierarchy, module_type=current.module_type,
                      direction=None, bit_keys=[f"{context}:const:{value}"],
                      hidden=False, bit_indices=[0], constant_value=value)

    def cell(self, instance_name, cell_name, cell_data, graph):
        pin_directions = cell_data.get("port_directions", {})
        connections = cell_data.get("connections", {})
        cell_id = f"{instance_name}:cell:{cell_name}"

        # Save this cell even if its opposite pins have no named signal.
        if cell_id not in graph.model.cells:
            graph.model.cells[cell_id] = Cell(
                id=cell_id,
                name=cell_name,
                cell_type=cell_data["type"],
                hierarchy=instance_name,
                pins={
                    pin_name: CellPin(
                        id=f"{cell_id}:pin:{pin_name}",
                        name=pin_name,
                        direction=pin_directions[pin_name],
                        bit_keys=[
                            f"{instance_name}:bit:{bit}"
                            if isinstance(bit, int)
                            else f"{instance_name}:const:{bit}"
                            for bit in pin_bits
                        ],
                    )
                    for pin_name, pin_bits in connections.items()
                },
                is_sequential=(cell_data["type"] in SEQUENTIAL_CELL_TYPES
                               or cell_data["type"].startswith((
                                   '$_DFF', '$_SDFF', '$_ADFF', '$_ALDFF',
                                   '$_DLATCH', '$_SR_', '$_FF_'))),
                is_submodule=cell_data["type"] in self.index.modules,
            )

        return graph.model.cells[cell_id]

    @staticmethod
    def bit_dependencies(cell_type, connections, pin_directions, current_bits, direction):
        """Exact lane mapping for supported equal-width cells; otherwise over-approximate.

        This is structural dependency, not value-dependent simulation.
        """
        entry, exit_direction = Connectivity.pin_directions(direction)
        lane_pins = {
            "$and": {"A", "B", "Y"}, "$or": {"A", "B", "Y"},
            "$xor": {"A", "B", "Y"}, "$xnor": {"A", "B", "Y"},
            "$not": {"A", "Y"}, "$buf": {"A", "Y"},
            "$pos": {"A", "Y"}, "$_BUF_": {"A", "Y"},
            "$mux": {"A", "B", "Y"},
        }.get(cell_type, set())
        if cell_type in SEQUENTIAL_CELL_TYPES:
            lane_pins = {"D", "Q"}
        equal_width = bool(lane_pins) and len({len(connections[p]) for p in lane_pins
                                              if p in connections}) == 1
        result = set()
        for source_pin, source_bits in connections.items():
            if pin_directions.get(source_pin) not in {entry, "inout"}:
                continue
            positions = [pos for pos, bit in enumerate(source_bits) if bit in current_bits]
            if not positions:
                continue
            for target_pin, target_bits in connections.items():
                if pin_directions.get(target_pin) not in {exit_direction, "inout"}:
                    continue
                if equal_width and source_pin in lane_pins and target_pin in lane_pins:
                    result.update((target_pin, pos) for pos in positions)
                else:
                    result.update((target_pin, pos) for pos in range(len(target_bits)))
        return result

