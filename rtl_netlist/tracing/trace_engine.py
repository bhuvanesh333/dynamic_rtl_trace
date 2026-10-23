"""Incremental signal exploration and explicit, on-demand bit tracing."""
from rtl_netlist.tracing.bfs_graph import BFSGraph
from rtl_netlist.tracing.connectivity import Connectivity
from rtl_netlist.models import TraceSelection


class TraceEngine:
    def __init__(self, index):
        self.index = index
        self.connectivity = Connectivity(index)

    @staticmethod
    def validate_direction(direction):
        if direction not in {"forward", "backward"}:
            raise ValueError("Direction must be 'forward' or 'backward'")

    @staticmethod
    def validate_selection(signal, selection):
        if selection.signal_id != signal.id:
            raise ValueError("Selection must refer to the supplied signal")
        if selection.mode == "bit" and not selection.bits.issubset(signal.bit_indices):
            raise ValueError(f"Invalid selected bits for '{signal.id}'")

    def start_trace(self, selection: TraceSelection, direction, *, observer=None):
        self.validate_direction(direction)
        root = self.index.signal_by_id(selection.signal_id)
        self.validate_selection(root, selection)
        graph = BFSGraph(root, selection, direction, observer=observer)
        with graph.observe(observer):
            self._drain_queue(graph)
        return graph

    def explore_signal(self, graph, selection: TraceSelection, direction=None, *, step_by_step=False):
        if selection.mode != "signal":
            raise ValueError("explore_signal requires a signal-mode selection")
        return self.trace(graph, selection, direction, step_by_step=step_by_step)

    def trace_bits(self, graph, selection: TraceSelection, direction=None, *, step_by_step=False):
        if selection.mode != "bit":
            raise ValueError("trace_bits requires explicit selected bits")
        return self.trace(graph, selection, direction, step_by_step=step_by_step)

    def _drain_queue(self, graph):
        while graph.queue:
            selection, direction = graph.queue.popleft()
            self.expand(graph, selection, direction)

    def expand(self, graph, selection: TraceSelection, direction):
        self.validate_direction(direction)
        current = graph.signal(selection.signal_id)
        self.validate_selection(current, selection)
        key = (current.id, direction)
        if selection.mode == "signal":
            if key not in graph.signal_expanded:
                self._discover_signal(graph, current, direction)
                graph.signal_expanded.add(key)
        else:
            expanded = graph.bit_expanded.setdefault(key, set())
            pending = selection.bits - expanded
            if pending:
                self._refine_bits(graph, current, pending, direction)
                expanded.update(pending)

    def trace(self, graph, selection: TraceSelection, direction=None, *, step_by_step=False):
        """Expand the selection and return paths to the next visible endpoints.

        Signal selections discover topology; bit selections calculate only the
        missing bit mappings. Hidden signals are followed automatically.
        """
        direction = direction or graph.direction
        self.validate_direction(direction)
        paths = []
        stack = [(selection, [], frozenset())]
        while stack:
            current, path, visited = stack.pop()
            self.expand(graph, current, direction)
            self._drain_queue(graph)
            edges = graph.connections(current, direction)
            if not edges and path:
                paths.append((path, current))
            for edge in reversed(edges):
                target = edge.target_selection()
                next_path = path + [edge]
                if (step_by_step or not graph.signal(target.signal_id).hidden
                        or target in visited or target == current):
                    paths.append((next_path, target))
                else:
                    stack.append((target, next_path, visited | {current}))
        return paths

    def _connect_signal_wires(self, graph, current, path, module, wires, cell, direction, kind=None):
        for target in self.connectivity.signals_for_wires(graph, path, module, wires):
            if target.id != current.id:
                graph.connect_signal(current.id, target, cell, direction, kind)

    def _connect_bit_wires(self, graph, current, path, module, wire_pairs, cell, direction, kind=None):
        wires = {wire for _, wire in wire_pairs}
        for target in self.connectivity.signals_for_wires(graph, path, module, wires):
            pairs = self.connectivity.map_to_indices(current, target, wire_pairs)
            graph.connect_bits(current.id, target, cell, pairs, direction, kind)

    def _parent(self, current, graph):
        instance = self.index.model.instances[current.hierarchy]
        if instance.parent_id is None:
            return None
        path = instance.parent_id
        module = self.index.modules[self.index.model.instances[path].module_type]
        data = module['cells'][instance.name]
        cell = self.connectivity.cell(path, instance.name, data, graph)
        return path, module, data, cell

    def _discover_signal(self, graph, current, direction):
        """Discover whole-signal connectivity without calling bit dependencies."""
        if current.constant_value is not None:
            return
        c = self.connectivity
        instance = current.hierarchy
        module = self.index.modules[current.module_type]
        wires = c.wires(current)
        _, exit_direction = c.pin_directions(direction)

        def constant(value, context, cell=None):
            graph.connect_signal(current.id, c.constant(current, value, context), cell, direction)

        for _, value, context in c.literal_occurrences(current):
            constant(value, context)
        self._connect_signal_wires(graph, current, instance, module, wires, None, direction, 'alias')

        parent = self._parent(current, graph)
        if parent is not None:
            path, parent_module, data, cell = parent
            parent_wires = set()
            for pin, port in module.get('ports', {}).items():
                if port.get('direction') not in {exit_direction, 'inout'}:
                    continue
                for pos, _, target_wire in c.port_links(
                        port.get('bits', []), data.get('connections', {}).get(pin, []), wires):
                    if isinstance(target_wire, int):
                        parent_wires.add(target_wire)
                    else:
                        constant(target_wire, f'{cell.id}:pin:{pin}:{pos}', cell)
            self._connect_signal_wires(graph, current, path, parent_module, parent_wires, cell, direction)

        for name, data, matched_pins in c.connected_cells(module, wires, direction):
            cell = c.cell(instance, name, data, graph)
            connections = data.get('connections', {})
            if cell.is_submodule:
                child_path = f'{instance}.{name}'
                child = self.index.modules[self.index.model.instances[child_path].module_type]
                for pin in matched_pins:
                    has_child_wire = False
                    for pos, _, target_wire in c.port_links(connections[pin], child['ports'][pin]['bits'], wires):
                        if isinstance(target_wire, int):
                            has_child_wire = True
                        else:
                            constant(target_wire, f'{cell.id}:pin:{pin}:{pos}', cell)
                    if has_child_wire:
                        target = c.signal(graph, child_path, pin)
                        graph.connect_signal(current.id, target, cell, direction)
            else:
                target_wires = set()
                for pin, bits in connections.items():
                    if data.get('port_directions', {}).get(pin) not in {exit_direction, 'inout'}:
                        continue
                    for pos, wire in enumerate(bits):
                        if isinstance(wire, int):
                            target_wires.add(wire)
                        else:
                            constant(wire, f'{cell.id}:pin:{pin}:{pos}', cell)
                self._connect_signal_wires(graph, current, instance, module, target_wires, cell, direction)

    def _refine_bits(self, graph, current, selected_bits, direction):
        if current.constant_value is not None:
            return
        c = self.connectivity
        instance = current.hierarchy
        module = self.index.modules[current.module_type]
        source_wires = c.wire_indices(current, selected_bits)
        wires = set(source_wires.values())
        _, exit_direction = c.pin_directions(direction)

        def constant(index, value, context, cell=None):
            graph.connect_bits(current.id, c.constant(current, value, context), cell, {(index, 0)}, direction)

        for index, value, context in c.literal_occurrences(current):
            if index in selected_bits:
                constant(index, value, context)
        self._connect_bit_wires(graph, current, instance, module, set(source_wires.items()),
                                None, direction, 'alias')

        parent = self._parent(current, graph)
        if parent is not None:
            path, parent_module, data, cell = parent
            pairs = set()
            for pin, port in module.get('ports', {}).items():
                if port.get('direction') not in {exit_direction, 'inout'}:
                    continue
                for pos, index, target_wire in c.indexed_port_links(
                        port.get('bits', []), data.get('connections', {}).get(pin, []), source_wires):
                    if isinstance(target_wire, int):
                        pairs.add((index, target_wire))
                    else:
                        constant(index, target_wire, f'{cell.id}:pin:{pin}:{pos}', cell)
            self._connect_bit_wires(graph, current, path, parent_module, pairs, cell, direction)

        for name, data, matched_pins in c.connected_cells(module, wires, direction):
            connections = data.get('connections', {})
            matched_wires = {wire for pin in matched_pins for wire in connections[pin]
                             if isinstance(wire, int) and wire in wires}
            connected = {index: wire for index, wire in source_wires.items() if wire in matched_wires}
            cell = c.cell(instance, name, data, graph)
            if cell.is_submodule:
                child_path = f'{instance}.{name}'
                child = self.index.modules[self.index.model.instances[child_path].module_type]
                for pin in matched_pins:
                    pairs = set()
                    for pos, index, target_wire in c.indexed_port_links(
                            connections[pin], child['ports'][pin]['bits'], connected):
                        if isinstance(target_wire, int):
                            pairs.add((index, target_wire))
                        else:
                            constant(index, target_wire, f'{cell.id}:pin:{pin}:{pos}', cell)
                    target = c.signal(graph, child_path, pin)
                    pairs = c.map_to_indices(current, target, pairs)
                    graph.connect_bits(current.id, target, cell, pairs, direction)
            else:
                pairs = set()
                for index, wire in connected.items():
                    for pin, pos in c.bit_dependencies(cell.cell_type, connections,
                                                       data.get('port_directions', {}), {wire}, direction):
                        target_wire = connections[pin][pos]
                        if isinstance(target_wire, int):
                            pairs.add((index, target_wire))
                        else:
                            constant(index, target_wire, f'{cell.id}:pin:{pin}:{pos}', cell)
                self._connect_bit_wires(graph, current, instance, module, pairs, cell, direction)
