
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

    @classmethod
    def from_file(cls, netlist_json_path: Path | str, cache_size=2) -> "NetlistJsonParser":
        from rtl_netlist.ijson_loader import IjsonModuleStore
        return cls({"modules": IjsonModuleStore(netlist_json_path, cache_size=cache_size)})

    def close(self):
        close = getattr(self.modules, "close", None)
        if close is not None:
            close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def start(self, instance_name, signal_name, direction, bit_index=None,
              bit_range=None) -> BFSGraph:
        """Trace a full signal, one RTL bit, or an inclusive RTL bit range."""
        if direction not in {"forward", "backward"}:
            raise ValueError("Direction must be 'forward' or 'backward'")
        
        root_signal = self.search_signal(instance_name, signal_name,
                                         bit_index=bit_index, bit_range=bit_range)
        bfs = BFSGraph(root_signal)

        # Expand the root, then follow hidden signals to visible endpoints.
        while bfs.queue:
            current_id = bfs.queue.popleft()
            current_signal = bfs.model.signals[current_id]
            self.expand_signal(current_signal.hierarchy, current_signal.name, bfs, direction,
                               signal_id=current_id)

        return bfs

    def search_signal(self, instance_name: str, signal_name: str,
                      bit_index=None, bit_ids=None, bit_range=None) -> Signal:
        """Find a signal using an exact module instance path."""
        if sum(value is not None for value in (bit_index, bit_ids, bit_range)) > 1:
            raise ValueError("Specify only one of bit_index, bit_ids, or bit_range")
        if bit_range is not None:
            if (not isinstance(bit_range, (tuple, list)) or len(bit_range) != 2
                    or any(type(index) is not int for index in bit_range)):
                raise ValueError("bit_range must contain two integer RTL indices")
        if not self.hierarchy.instances:
            self.build_module_hierarchy()
        if instance_name not in self.hierarchy.instances:
            raise ValueError(f"Module instance not found: {instance_name}")
        module_type = self.hierarchy.instances[instance_name].module_type
        
        if module_type not in self.modules:
            raise ValueError(f"Module not found: {instance_name}")

        module = self.modules[module_type]
        netnames = module.get("netnames", {})          

        if signal_name not in netnames:
            raise ValueError(
                f"Signal '{signal_name}' not found in module '{instance_name}'"
            )

        signal_id = f"{instance_name}.{signal_name}"

        signal_data = netnames[signal_name]
        bits = signal_data.get("bits", [])
        offset = signal_data.get("offset", 0)
        indices = [offset + (len(bits) - 1 - pos if signal_data.get("upto", 0) else pos)
                   for pos in range(len(bits))]
        selected = list(range(len(bits)))
        if bit_index is not None:
            if bit_index not in indices:
                raise ValueError(f"Bit {bit_index} outside signal '{signal_id}': {indices}")
            selected = [indices.index(bit_index)]
        elif bit_range is not None:
            low, high = sorted(bit_range)
            if low < offset or high >= offset + len(bits):
                raise ValueError(f"Range {bit_range} outside signal '{signal_id}': {indices}")
            selected = [pos for pos, index in enumerate(indices) if low <= index <= high]
        elif bit_ids is not None:
            selected = [pos for pos, bit in enumerate(bits)
                        if isinstance(bit, int) and bit in bit_ids]
        if not selected:
            raise ValueError(f"No selected bits in signal '{signal_id}'")
        if bit_index is not None or bit_ids is not None or bit_range is not None:
            signal_id += "[" + ",".join(str(indices[pos]) for pos in selected) + "]"
        port_data = module.get("ports", {}).get(signal_name, {})

        signal = Signal(
            id=signal_id,
            name=signal_name,
            hierarchy=instance_name,
            module_type=module_type,
            direction=port_data.get("direction"),
            bit_keys=[
                f"{instance_name}:bit:{bit}"
                if isinstance(bit, int)
                else f"{instance_name}:const:{bit}"
                for bit in (bits[pos] for pos in selected)
            ],
            hidden=signal_data.get("hide_name", 0) == 1,
            bit_indices=[indices[pos] for pos in selected],
        )

        return signal

    
    def expand_signal(self, instance_name, signal_name, bfs : BFSGraph, direction,
                      signal_id=None):
        if instance_name not in self.hierarchy.instances:
            raise ValueError(f"Module instance not found: {instance_name}")
        current = bfs.model.signals[signal_id or f"{instance_name}.{signal_name}"]
        key = (current.id, direction)
        if key in bfs.expanded:
            return

        current_instance = self.hierarchy.instances[instance_name]
        module = self.modules[current_instance.module_type]

        # Constants are values, not shared wires.
        prefix = f"{instance_name}:bit:"
        current_bits = {int(bit[len(prefix):]) for bit in current.bit_keys
                        if bit.startswith(prefix)}
        # Keep the old whole-signal behavior unless this branch selects bits.
        bit_selected = current.id != f"{instance_name}.{signal_name}"

        def next_signal(path, name, bits):
            return self.search_signal(path, name, bit_ids=bits if bit_selected else None)

        entry_direction = "input" if direction == "forward" else "output"
        exit_direction = "output" if direction == "forward" else "input"

        # A child output (or input in reverse) crosses back to its parent.
        if current_instance.parent_id is not None:
            parent_path = current_instance.parent_id
            child_instance_name = current_instance.name
            parent_module = self.modules[self.hierarchy.instances[parent_path].module_type]
            instance = parent_module["cells"][child_instance_name]
            boundary_cell = self._get_cell(parent_path, child_instance_name, instance, bfs)
            for port_name, port in module.get("ports", {}).items():
                if port.get("direction") not in {exit_direction, "inout"}:
                    continue
                port_bits = port.get("bits", [])
                mapped = {
                    parent_bit
                    for child_bit, parent_bit in zip(
                        port_bits, instance.get("connections", {}).get(port_name, [])
                    )
                    if child_bit in current_bits and isinstance(parent_bit, int)
                }
                for name, data in {**parent_module.get("ports", {}), **parent_module.get("netnames", {})}.items():
                    if mapped.intersection(data.get("bits", [])):
                        bfs.add_connection(current.id, next_signal(parent_path, name, mapped), boundary_cell)

        for cell_name, cell_data in module.get("cells", {}).items():
            pin_directions = cell_data.get("port_directions", {})
            connections = cell_data.get("connections", {})

            connected = any(
                pin_directions.get(pin_name) in {entry_direction, "inout"}
                and current_bits.intersection(pin_bits)
                for pin_name, pin_bits in connections.items()
            )

            if not connected:
                continue

            cell = self._get_cell(instance_name, cell_name, cell_data, bfs)

            if cell.is_submodule:
                child_path = f"{instance_name}.{cell_name}"
                child_instance = self.hierarchy.instances[child_path]
                for pin_name, pin_bits in connections.items():
                    if pin_directions.get(pin_name) in {entry_direction, "inout"} and current_bits.intersection(pin_bits):
                        child_bits = self.modules[child_instance.module_type]["ports"][pin_name]["bits"]
                        mapped = {child_bit for parent_bit, child_bit in zip(pin_bits, child_bits)
                                  if parent_bit in current_bits and isinstance(child_bit, int)}
                        if not mapped:
                            continue
                        child_signal = next_signal(child_path, pin_name, mapped)
                        bfs.add_connection(current.id, child_signal, cell)
                continue

            next_bits = {
                bit
                for pin_name, pin_bits in connections.items()
                if pin_directions.get(pin_name) == exit_direction
                for bit in pin_bits
                if isinstance(bit, int)
            }

            if bit_selected:
                next_bits = self._dependent_bits(cell.cell_type, connections,
                                                 pin_directions, current_bits, direction)

            for next_name, next_data in module["netnames"].items():
                if next_name == signal_name and not bit_selected:
                    continue

                if next_bits.intersection(next_data.get("bits", [])):
                    target = next_signal(instance_name, next_name, next_bits)
                    if target.id != current.id:
                        bfs.add_connection(current.id, target, cell)
                    
        bfs.expanded.add(key)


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
    def _dependent_bits(cell_type, connections, pin_directions, current_bits, direction):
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
                    result.update(target_bits[pos] for pos in positions)
                else:
                    result.update(target_bits)
        return {bit for bit in result if isinstance(bit, int)}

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

            source = module.get("attributes", {}).get("src", "")

            # Examples: register_top.sv:20.8 or C:/rtl/register_top.sv:20.8-80.1
            location = re.match(r"^(.*):(\d+)\.(\d+)(?:-.*)?$", source)
            if not location:
                continue

            source_path = normalize_path(location.group(1))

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

            if not path_matches:
                continue

            for path in instance_paths:
                matches.append({
                    "module": netlist_name,
                    "instance_path": path,
                    "signal": signal_name,
                    "file_path": source_path,
                    "line": int(location.group(2)),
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
