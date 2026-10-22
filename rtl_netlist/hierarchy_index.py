"""Module-instance indexing and RTL source lookup, independent of graph traversal."""
from pathlib import Path
import re
from rtl_netlist.models import HierarchyModel, ModuleInstance, Signal


class HierarchyIndex:
    def __init__(self, modules, source_base_dir=None):
        self.modules = modules
        self.model = HierarchyModel()
        self.source_base_dir = source_base_dir

    def ensure_built(self):
        if not self.model.instances:
            self.build()

    def signal_by_id(self, signal_id):
        self.ensure_built()
        instance, separator, name = signal_id.rpartition(".")
        while separator:
            if instance in self.model.instances:
                module = self.modules[self.model.instances[instance].module_type]
                if name in module.get("netnames", {}) or name in module.get("ports", {}):
                    return self.signal(instance, name)
            prefix, separator, part = instance.rpartition(".")
            name = part + "." + name
            instance = prefix
        raise ValueError(f"Signal not found: {signal_id}")

    def signal(self, instance_name: str, signal_name: str) -> Signal:
        """Return the complete signal; selections belong to traversal state."""
        if not self.model.instances:
            self.build()
        if instance_name not in self.model.instances:
            raise ValueError(f"Module instance not found: {instance_name}")
        module_type = self.model.instances[instance_name].module_type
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


    def find(self, module_name, signal_name, file_path):
        if not self.model.instances:
            self.build()

        def normalize_path(value):
            # Normalize Windows separators without changing path case.
            return str(value).replace("\\", "/").rstrip("/")

        requested_path = normalize_path(file_path)
        matches = []
        instances_by_type = {}
        for path in self.model.instances_by_rtl_name.get(module_name, []):
            instance = self.model.instances[path]
            instances_by_type.setdefault(instance.module_type, []).append(path)

        for netlist_name, instance_paths in instances_by_type.items():
            module = self.modules[netlist_name]

            if signal_name not in module.get("netnames", {}):
                continue

            instance = self.model.instances[instance_paths[0]]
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


    def build(self) -> HierarchyModel:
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

        self.model = hierarchy
        return self.model

