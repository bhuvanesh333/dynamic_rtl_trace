
from pathlib import Path
import re
from collections.abc import Mapping
from rtl_netlist.bfs_graph import BFSGraph
from rtl_netlist.models import Cell, CellPin, HierarchyModel, ModuleInstance, Signal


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

TRANSPARENT_CELL_TYPES = {
    "$buf",
    "$pos",
    "$_BUF_",
}

class NetlistJsonParser:

    def __init__(self,netlist_data : dict):
        self.modules: Mapping = netlist_data.get("modules", {})
        self.hierarchy = HierarchyModel()
        self.source_base_dir = None

    @classmethod
    def from_file(cls, netlist_json_path: Path | str, cache_size=2, *, source_base_dir=None) -> "NetlistJsonParser":
        from rtl_netlist.ijson_loader import IjsonModuleStore
        parser = cls({"modules": IjsonModuleStore(netlist_json_path, cache_size=cache_size)})
        # main.py runs Yosys from the directory containing the netlist.
        parser.source_base_dir = Path(source_base_dir).resolve() if source_base_dir is not None else Path(netlist_json_path).resolve().parent
        return parser

    def close(self):
        close = getattr(self.modules, "close", None)
        if close is not None:
            close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def start(self, instance_name, signal_name, direction, bit_range=None) -> BFSGraph:
        """Create one signal root; expand selected bits to visible endpoints."""
        self._validate_direction(direction)
        root = self.search_signal(instance_name, signal_name)
        bfs = BFSGraph(root, self.select_bits(root, bit_range), direction)
        self._drain_queue(bfs)
        return bfs

    @staticmethod
    def _validate_direction(direction):
        if direction not in {"forward", "backward"}:
            raise ValueError("Direction must be 'forward' or 'backward'")

    @staticmethod
    def select_bits(signal, bit_range=None):
        """Resolve an inclusive RTL range without changing signal identity."""
        if bit_range is None:
            return frozenset(signal.bit_indices)
        if (not isinstance(bit_range, (tuple, list)) or len(bit_range) != 2
                or any(type(index) is not int for index in bit_range)):
            raise ValueError("bit_range must contain two integer RTL indices")
        low, high = sorted(bit_range)
        available = set(signal.bit_indices)
        if not available or low < min(available) or high > max(available):
            raise ValueError(f"Range {bit_range} outside signal '{signal.id}'")
        return frozenset(index for index in available if low <= index <= high)

    def search_signal(self, instance_name: str, signal_name: str) -> Signal:
        """Return the complete signal; selections belong to traversal state."""
        if not self.hierarchy.instances:
            self.build_module_hierarchy()
        if instance_name not in self.hierarchy.instances:
            raise ValueError(f"Module instance not found: {instance_name}")
        module_type = self.hierarchy.instances[instance_name].module_type
        module = self.modules[module_type]
        data = module.get("netnames", {}).get(signal_name)
        if data is None:
            data = module.get("ports", {}).get(signal_name)
        if data is None:
            raise ValueError(f"Signal '{signal_name}' not found in module '{instance_name}'")
        bits = data.get("bits", [])
        if not bits:
            raise ValueError(f"No bits in signal '{instance_name}.{signal_name}'")
        offset = data.get("offset", 0)
        indices = [offset + (len(bits) - 1 - pos if data.get("upto", 0) else pos)
                   for pos in range(len(bits))]
        return Signal(
            id=f"{instance_name}.{signal_name}", name=signal_name,
            hierarchy=instance_name, module_type=module_type,
            direction=module.get("ports", {}).get(signal_name, {}).get("direction"),
            bit_keys=[f"{instance_name}:bit:{bit}" if isinstance(bit, int)
                      else f"{instance_name}:const:{bit}" for bit in bits],
            hidden=data.get("hide_name", 0) == 1, bit_indices=indices)

    def _drain_queue(self, bfs):
        while bfs.queue:
            signal_id, bits, direction = bfs.queue.popleft()
            signal = bfs.model.signals[signal_id]
            self.expand_signal(signal.hierarchy, signal.name, bfs, direction,
                               signal_id=signal_id, active_bits=bits)

    def expand_signal(self, instance_name, signal_name, bfs: BFSGraph, direction,
                      signal_id=None, active_bits=None):
        self._validate_direction(direction)
        current = bfs.model.signals[signal_id or f"{instance_name}.{signal_name}"]
        if current.hierarchy != instance_name or current.name != signal_name:
            raise ValueError("Signal does not belong to the requested instance/name")
        active = set(current.bit_indices if active_bits is None else active_bits)
        if not active.issubset(current.bit_indices):
            raise ValueError(f"Invalid selected bits for '{current.id}'")
        expanded = bfs.expanded.setdefault((current.id, direction), set())
        pending = active - expanded
        if not pending:
            return
        if current.constant_value is not None:
            expanded.update(pending)
            return

        def constant(index, value, context, cell=None):
            # Scope literals to their occurrence, never match unrelated equal values.
            endpoint = Signal(
                id=f"{context}:const:{value}", name=f"1'b{value}",
                hierarchy=instance_name, module_type=current.module_type,
                direction=None, bit_keys=[f"{context}:const:{value}"],
                hidden=False, bit_indices=[0], constant_value=value)
            bfs.add_connection(current.id, endpoint, cell, {(index, 0)}, direction)

        for index, key in zip(current.bit_indices, current.bit_keys):
            if index in pending and key.startswith(f"{instance_name}:const:"):
                constant(index, key.rsplit(":", 1)[1], f"{current.id}:bit:{index}")
        instance_info = self.hierarchy.instances[instance_name]
        module = self.modules[instance_info.module_type]
        prefix = f"{instance_name}:bit:"
        source_wires = {index: int(key[len(prefix):])
                        for index, key in zip(current.bit_indices, current.bit_keys)
                        if index in pending and key.startswith(prefix)}
        entry = "input" if direction == "forward" else "output"
        exit_direction = "output" if direction == "forward" else "input"

        def connect(path, name, wire_pairs, cell):
            # Convert wire-ID pairs to explicit RTL index pairs (including aliases).
            target_id = f"{path}.{name}"
            target = bfs.model.signals.get(target_id)
            if target is None:
                target = self.search_signal(path, name)
            target_prefix = f"{path}:bit:"
            pairs = {(source_index, target_index)
                     for source_index, target_wire in wire_pairs
                     for target_index, key in zip(target.bit_indices, target.bit_keys)
                     if key == f"{target_prefix}{target_wire}"
                     and not (target.id == current.id and source_index == target_index)}
            bfs.add_connection(current.id, target, cell, pairs, direction)

        if instance_info.parent_id is not None:
            parent_path = instance_info.parent_id
            parent_module = self.modules[self.hierarchy.instances[parent_path].module_type]
            instance_data = parent_module["cells"][instance_info.name]
            cell = self._get_cell(parent_path, instance_info.name, instance_data, bfs)
            for port_name, port in module.get("ports", {}).items():
                if port.get("direction") not in {exit_direction, "inout"}:
                    continue
                pairs = set()
                for pos, (child_wire, parent_wire) in enumerate(zip(port.get("bits", []),
                        instance_data.get("connections", {}).get(port_name, []))):
                    for index, wire in source_wires.items():
                        if wire != child_wire:
                            continue
                        if isinstance(parent_wire, int):
                            pairs.add((index, parent_wire))
                        else:
                            constant(index, parent_wire, f"{cell.id}:pin:{port_name}:{pos}", cell)
                if pairs:
                    for name in dict.fromkeys([*parent_module.get("ports", {}),
                                               *parent_module.get("netnames", {})]):
                        connect(parent_path, name, pairs, cell)

        for cell_name, data in module.get("cells", {}).items():
            directions = data.get("port_directions", {})
            connections = data.get("connections", {})
            connected = {index: wire for index, wire in source_wires.items()
                         if any(directions.get(pin) in {entry, "inout"} and wire in bits
                                for pin, bits in connections.items())}
            if not connected:
                continue
            cell = self._get_cell(instance_name, cell_name, data, bfs)
            if cell.is_submodule:
                child_path = f"{instance_name}.{cell_name}"
                child_module = self.modules[self.hierarchy.instances[child_path].module_type]
                for pin, parent_bits in connections.items():
                    if directions.get(pin) not in {entry, "inout"}:
                        continue
                    child_bits = child_module["ports"][pin]["bits"]
                    pairs = set()
                    for pos, (parent_wire, child_wire) in enumerate(zip(parent_bits, child_bits)):
                        for index, wire in connected.items():
                            if wire != parent_wire:
                                continue
                            if isinstance(child_wire, int):
                                pairs.add((index, child_wire))
                            else:
                                constant(index, child_wire, f"{cell.id}:pin:{pin}:{pos}", cell)
                    if pairs:
                        connect(child_path, pin, pairs, cell)
            else:
                pairs = set()
                for index, wire in connected.items():
                    for pin, pos in self._dependent_connections(
                            cell.cell_type, connections, directions, {wire}, direction):
                        target_wire = connections[pin][pos]
                        if isinstance(target_wire, int):
                            pairs.add((index, target_wire))
                        else:
                            constant(index, target_wire, f"{cell.id}:pin:{pin}:{pos}", cell)
                if pairs:
                    for name in dict.fromkeys([*module.get("ports", {}),
                                               *module.get("netnames", {})]):
                        connect(instance_name, name, pairs, cell)
        expanded.update(pending)

    def connection_paths(self, bfs, signal_id, active_bits, direction, step_by_step=False):
        """Return bit-filtered paths and endpoint selections for CLI navigation."""
        self._validate_direction(direction)
        paths = []
        initial = (signal_id, frozenset(active_bits))
        stack = [(initial, [], frozenset())]
        while stack:
            (node_id, bits), path, visited = stack.pop()
            state = (node_id, bits)
            signal = bfs.model.signals[node_id]
            self.expand_signal(signal.hierarchy, signal.name, bfs, direction,
                               signal_id=node_id, active_bits=bits)
            self._drain_queue(bfs)
            edges = bfs.connections(node_id, bits, direction)
            if not edges and path:
                paths.append((path, state))
            for edge in reversed(edges):
                target_bits = frozenset(b for _, b in edge.bit_pairs)
                next_state = (edge.target, target_bits)
                next_path = path + [edge]
                if (step_by_step or not bfs.model.signals[edge.target].hidden
                        or next_state in visited or next_state == state):
                    paths.append((next_path, next_state))
                else:
                    stack.append((next_state, next_path, visited | {state}))
        return paths

    def _get_cell(self, instance_name, cell_name, cell_data, bfs):
        pin_directions = cell_data.get("port_directions", {})
        connections = cell_data.get("connections", {})
        cell_id = f"{instance_name}:cell:{cell_name}"

        # Save this cell even if its opposite pins have no named signal.
        if cell_id not in bfs.model.cells:
            bfs.model.cells[cell_id] = Cell(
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
                is_sequential=cell_data["type"] in SEQUENTIAL_CELL_TYPES,
                is_transparent=cell_data["type"] in TRANSPARENT_CELL_TYPES,
                is_submodule=cell_data["type"] in self.modules,
            )

        return bfs.model.cells[cell_id]

    @staticmethod
    def _dependent_connections(cell_type, connections, pin_directions, current_bits, direction):
        """Exact lane mapping for supported equal-width cells; otherwise over-approximate.

        This is structural dependency, not value-dependent simulation.
        """
        entry = "input" if direction == "forward" else "output"
        exit_direction = "output" if direction == "forward" else "input"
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

    def find_modules(self, module_name, signal_name, file_path):
        if not self.hierarchy.instances:
            self.build_module_hierarchy()

        def normalize_path(value):
            # Normalize Windows separators without changing path case.
            return str(value).replace("\\", "/").rstrip("/")

        requested_path = normalize_path(file_path)
        matches = []
        instances_by_type = {}
        for path in self.hierarchy.instances_by_rtl_name.get(module_name, []):
            instance = self.hierarchy.instances[path]
            instances_by_type.setdefault(instance.module_type, []).append(path)

        for netlist_name, instance_paths in instances_by_type.items():
            module = self.modules[netlist_name]

            if signal_name not in module.get("netnames", {}):
                continue

            instance = self.hierarchy.instances[instance_paths[0]]
            if instance.source_file is None or instance.source_line is None:
                continue

            source_path = normalize_path(instance.source_file)

            # A relative source path can match the end of the supplied full path.
            is_absolute = (
                source_path.startswith("/")
                or re.match(r"^[A-Za-z]:/", source_path) is not None
            )
            if is_absolute:
                path_matches = requested_path == source_path
            else:
                path_matches = (
                    requested_path == source_path
                    or requested_path.endswith("/" + source_path)
                )
                if self.source_base_dir is not None:
                    resolved_source = (self.source_base_dir / source_path).resolve()
                    resolved_requested = Path(requested_path).resolve()
                    if resolved_source == resolved_requested:
                        path_matches = True
                        source_path = resolved_source.as_posix()

            if not path_matches:
                continue

            for path in instance_paths:
                matches.append({
                    "module": netlist_name,
                    "instance_path": path,
                    "signal": signal_name,
                    "file_path": source_path,
                    "line": instance.source_line,
                    "requested_file_path": requested_path,
                })

        return matches

    def build_module_hierarchy(self) -> HierarchyModel:
        """Index module instances without reading ports or signal connectivity.

        Uses lightweight metadata from the streaming loader when available.
        """
        hierarchy = HierarchyModel()
        children_by_type = {}
        referenced_types = set()

        metadata = getattr(self.modules, "metadata", None)
        if metadata is None:
            metadata = {
                name: {"attributes": module.get("attributes", {}),
                       "cell_types": [(cell_name, cell.get("type"))
                                      for cell_name, cell in module.get("cells", {}).items()
                                      if cell.get("type") in self.modules]}
                for name, module in self.modules.items()
            }

        for module_type, info in metadata.items():
            children = info["cell_types"]
            children_by_type[module_type] = children
            referenced_types.update(child_type for _, child_type in children)

        # Prefer explicit Yosys top attributes; otherwise use unreferenced modules.
        top_types = [
            name for name, info in metadata.items()
            if str(info["attributes"].get("top", "0")).strip("0") == "1"
        ]
        if not top_types:
            top_types = [name for name in self.modules if name not in referenced_types]
        if self.modules and not top_types:
            raise ValueError("No hierarchy root found; module references may be cyclic")

        pending = [(name, name, name, None, frozenset()) for name in top_types]
        while pending:
            instance_id, name, module_type, parent_id, ancestors = pending.pop()
            if module_type in ancestors:
                raise ValueError(f"Recursive module hierarchy at {instance_id}")
            if instance_id in hierarchy.instances:
                raise ValueError(f"Duplicate hierarchy path: {instance_id}")

            attributes = metadata[module_type]["attributes"]
            # Prefer preserved RTL metadata. The fallback supports the supplied
            # read_slang naming convention: abc$alu_unit.h_abc_1 -> abc.
            rtl_name = attributes.get("hdlname") or module_type
            if "hdlname" not in attributes and not module_type.startswith("$"):
                rtl_name = module_type.split("$", 1)[0]

            # Match the line suffix rather than splitting at ':' (Windows drives).
            source = attributes.get("src", "")
            source_match = re.match(r"^(.*?):(\d+)(?:\.\d+)?(?:-.*)?$", source)
            source_file = source_match.group(1) if source_match else source or None
            children = children_by_type[module_type]
            instance = ModuleInstance(
                id=instance_id,
                name=name,
                module_type=module_type,
                rtl_module_name=rtl_name,
                source_file=source_file,
                source_line=int(source_match.group(2)) if source_match else None,
                parent_id=parent_id,
                child_ids=[f"{instance_id}.{child_name}" for child_name, _ in children],
            )
            hierarchy.instances[instance_id] = instance
            hierarchy.instances_by_rtl_name.setdefault(rtl_name, []).append(instance_id)
            if parent_id is None:
                hierarchy.top_ids.append(instance_id)

            for child_name, child_type in reversed(children):
                pending.append((
                    f"{instance_id}.{child_name}", child_name, child_type,
                    instance_id, ancestors | {module_type},
                ))

        self.hierarchy = hierarchy
        return self.hierarchy
