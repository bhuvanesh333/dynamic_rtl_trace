
import json
from pathlib import Path
import re
from rtl_netlist.bfs_graph import BFSGraph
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

TRANSPARENT_CELL_TYPES = {
    "$buf",
    "$pos",
    "$_BUF_",
}

class NetlistJsonParser:

    def __init__(self,netlist_data : dict):
        self.modules:dict = netlist_data.get("modules",{})
        self.instances = {}
        self.parents = {}

    @classmethod
    def from_file(cls, netlist_json_path : Path | str) -> "NetlistJsonParser":
        netlist_data = cls._load_json(path = netlist_json_path)
        return cls(netlist_data=netlist_data)

    def start(self, module_name, signal_name, direction) -> BFSGraph:
        if direction not in {"forward", "backward"}:
            raise ValueError("Direction must be 'forward' or 'backward'")

        self.instances.setdefault(module_name, module_name)
        root_signal = self.search_signal(module_name, signal_name)
        bfs = BFSGraph(root_signal)

        # Expand the root, then follow hidden signals to visible endpoints.
        while bfs.queue:
            current_id = bfs.queue.popleft()
            current_signal = bfs.model.signals[current_id]
            self.expand_signal(current_signal.hierarchy, current_signal.name, bfs, direction)

        return bfs

    def search_signal(self, module_name: str, signal_name: str) -> Signal:
        module_type = self.instances.get(module_name, module_name)
        
        if module_type not in self.modules:
            raise ValueError(f"Module not found: {module_name}")

        module = self.modules[self.instances.get(module_name, module_name)]
        netnames = module.get("netnames", {})          

        if signal_name not in netnames:
            raise ValueError(
                f"Signal '{signal_name}' not found in module '{module_name}'"
            )

        signal_id = f"{module_name}.{signal_name}"

        signal_data = netnames[signal_name]
        port_data = module.get("ports", {}).get(signal_name, {})

        signal = Signal(
            id=signal_id,
            name=signal_name,
            hierarchy=module_name,
            module_type=module_type,
            direction=port_data.get("direction"),
            bit_keys=[
                f"{module_name}:bit:{bit}"
                if isinstance(bit, int)
                else f"{module_name}:const:{bit}"
                for bit in signal_data.get("bits", [])
            ],
            hidden=signal_data.get("hide_name", 0) == 1,
        )

        return signal

   
    def expand_signal(self, module_name, signal_name, bfs : BFSGraph, direction):
        current = bfs.model.signals[f"{module_name}.{signal_name}"]
        key = (current.id, direction)
        if key in bfs.expanded:
            return

        module = self.modules[self.instances.get(module_name, module_name)]

        # Constants are values, not shared wires.
        current_bits = {
            bit
            for bit in {**module.get("ports", {}), **module.get("netnames", {})}[signal_name]["bits"]
            if isinstance(bit, int)
        }

        entry_direction = "input" if direction == "forward" else "output"
        exit_direction = "output" if direction == "forward" else "input"

        # A child output (or input in reverse) crosses back to its parent.
        if module_name in self.parents:
            parent_path, instance_name, boundary_cell = self.parents[module_name]
            parent_module = self.modules[self.instances[parent_path]]
            instance = parent_module["cells"][instance_name]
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
                        bfs.add_connection(current.id, self.search_signal(parent_path, name), boundary_cell)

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

            cell_id = f"{module_name}:cell:{cell_name}"

            # Save this cell even if its opposite pins have no named signal.
            if cell_id not in bfs.model.cells:
                bfs.model.cells[cell_id] = Cell(
                    id=cell_id,
                    name=cell_name,
                    cell_type=cell_data["type"],
                    hierarchy=module_name,
                    pins={
                        pin_name: CellPin(
                            id=f"{cell_id}:pin:{pin_name}",
                            name=pin_name,
                            direction=pin_directions[pin_name],
                            bit_keys=[
                                f"{module_name}:bit:{bit}"
                                if isinstance(bit, int)
                                else f"{module_name}:const:{bit}"
                                for bit in pin_bits
                            ],
                        )
                        for pin_name, pin_bits in connections.items()
                    },
                    is_sequential=cell_data["type"] in SEQUENTIAL_CELL_TYPES,
                    is_transparent=cell_data["type"] in TRANSPARENT_CELL_TYPES,
                    is_submodule=cell_data["type"] in self.modules,
                )

            cell = bfs.model.cells[cell_id]

            if cell.is_submodule:
                child_path = f"{module_name}.{cell_name}"
                self.instances[child_path] = cell.cell_type
                self.parents[child_path] = (module_name, cell_name, cell)
                for pin_name, pin_bits in connections.items():
                    if pin_directions.get(pin_name) in {entry_direction, "inout"} and current_bits.intersection(pin_bits):
                        child_signal = self.search_signal(child_path, pin_name)
                        bfs.add_connection(current.id, child_signal, cell)
                continue

            next_bits = {
                bit
                for pin_name, pin_bits in connections.items()
                if pin_directions.get(pin_name) == exit_direction
                for bit in pin_bits
                if isinstance(bit, int)
            }

            for next_name, next_data in module["netnames"].items():
                if next_name == signal_name:
                    continue

                if next_bits.intersection(next_data.get("bits", [])):
                    next_signal = self.search_signal(module_name, next_name)
                    bfs.add_connection(current.id, next_signal, cell)
                    
        bfs.expanded.add(key)

    def find_modules(self, module_name, signal_name, file_path):

        def normalize_path(value):
            # Normalize Windows separators without changing path case.
            return str(value).replace("\\", "/").rstrip("/")

        requested_path = normalize_path(file_path)
        matches = []

        for netlist_name, module in self.modules.items():
            # Matches the naming convention in your current read_slang output.
            
            rtl_name = netlist_name.split("$", 1)[0]
            if rtl_name != module_name:
                continue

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

            matches.append({
                "module": netlist_name,
                "signal": signal_name,
                "file_path": source_path,
                "line": int(location.group(2)),
                "requested_file_path": requested_path,
            })

        return matches
    
    @staticmethod
    def _load_json(path : str | Path) -> dict:
        try:
            path = Path(path)
            
            if not path.exists():
                raise FileNotFoundError( f"Netlist file not found: {path}" )
            
            if not path.is_file():
                raise ValueError( f"Netlist path is not a file: {path}" )
            
            if path.suffix.lower() != ".json":
                raise ValueError( f"Expected JSON file, got: {path.suffix}" )
            
            with path.open("r", encoding="utf-8") as file:
                return json.load(file)

        except json.JSONDecodeError as e:
            raise ValueError(
                f"Invalid JSON file: {e}"
            ) from e