"""Instance-local, reversible gate substitutions for an accumulated trace graph."""
from collections import ChainMap
from copy import deepcopy
from dataclasses import replace
from urllib.parse import quote

from rtl_netlist.gate_synthesis import synthesize_cell
from rtl_netlist.loading.hierarchy_index import HierarchyIndex
from rtl_netlist.models import HierarchyModel, TraceSelection
from rtl_netlist.tracing.trace_engine import TraceEngine


class GateView:
    def __init__(self, index, yosys_executable=None):
        self.index = index
        self.yosys_executable = yosys_executable
        self.active = {}
        self.cache = {}

    def traversed_cells(self, graph):
        """Only original structural instances are selectable, including expanded ones."""
        cells = dict(self.active)
        names_by_type = {}
        for cell_id, cell in graph.model.cells.items():
            instance = self.index.model.instances.get(cell.hierarchy)
            if instance and instance.module_type not in names_by_type:
                names_by_type[instance.module_type] = set(
                    self.index.modules[instance.module_type].get('cells', {}))
            if instance and cell.name in names_by_type[instance.module_type]:
                cells[cell_id] = (cell, None)
        return [value[0] for _, value in sorted(cells.items())]

    def expand(self, graph, cell_id):
        if cell_id in self.active:
            return False
        cells = {cell.id: cell for cell in self.traversed_cells(graph)}
        if cell_id not in cells:
            raise ValueError('Select a cell from the traversed cell list')
        cell = cells[cell_id]
        module_type = self.index.model.instances[cell.hierarchy].module_type
        key = (module_type, cell.name)
        gates = self.cache.get(key)
        if gates is None:
            gates = synthesize_cell(self.index.modules, module_type, cell.name,
                                    self.yosys_executable)
        # Expanding a parent replaces any gate views inside its structural subtree.
        child_path = f'{cell.hierarchy}.{cell.name}'
        active = {key: value for key, value in self.active.items()
                  if value[0].hierarchy != child_path
                  and not value[0].hierarchy.startswith(child_path + '.')}
        active[cell_id] = (cell, gates)
        self._rebuild(graph, active)
        self.cache[key] = gates
        self.active = active
        return True

    def collapse(self, graph, cell_id=None):
        if cell_id is not None and cell_id not in self.active:
            raise ValueError('Selected cell is already structural')
        active = {} if cell_id is None else {
            key: value for key, value in self.active.items() if key != cell_id}
        self._rebuild(graph, active)
        self.active = active

    def _effective_index(self, active):
        overrides = {}
        instances = dict(self.index.model.instances)
        generated = []
        by_parent = {}
        for cell, gates in active.values():
            by_parent.setdefault(cell.hierarchy, []).append((cell, gates))
        for path, replacements in by_parent.items():
            instance = instances[path]
            module = deepcopy(self.index.modules[instance.module_type])
            module_type = f'@gate-view:{path}'
            while module_type in self.index.modules or module_type in overrides:
                module_type += '_'
            overrides[module_type] = module
            instances[path] = replace(instance, module_type=module_type,
                                      child_ids=list(instance.child_ids))
            for cell, gates in replacements:
                child_path = f'{path}.{cell.name}'
                instances[path].child_ids = [child for child in instances[path].child_ids
                                             if child != child_path]
                for descendant in list(instances):
                    if descendant == child_path or descendant.startswith(child_path + '.'):
                        del instances[descendant]
                generated.extend(self._insert_gates(module, cell, gates, path))
        index = HierarchyIndex(ChainMap(overrides, self.index.modules),
                               source_base_dir=self.index.source_base_dir)
        index.model = HierarchyModel(
            top_ids=list(self.index.model.top_ids), instances=instances,
            instances_by_rtl_module_name={
                name: [path for path in paths if path in instances]
                for name, paths in self.index.model.instances_by_rtl_module_name.items()},
        )
        return index, generated

    @staticmethod
    def _insert_gates(module, cell, gates, path):
        original = module['cells'].pop(cell.name)
        if set(gates['ports']) != set(original['connections']):
            raise ValueError('Synthesis changed the selected cell port interface')
        # Never assume synthesized wire numbers equal structural wire numbers.
        used_bits = [bit for section in ('ports', 'netnames')
                     for data in module.get(section, {}).values()
                     for bit in data.get('bits', []) if isinstance(bit, int)]
        used_bits.extend(bit for data in module['cells'].values()
                         for bits in data.get('connections', {}).values()
                         for bit in bits if isinstance(bit, int))
        used_bits.extend(bit for bits in original['connections'].values()
                         for bit in bits if isinstance(bit, int))
        next_bit = max(used_bits, default=1) + 1
        mapping = {}

        def wire(bit):
            nonlocal next_bit
            if not isinstance(bit, int):
                return bit
            if bit not in mapping:
                mapping[bit] = next_bit
                next_bit += 1
            return mapping[bit]

        prefix = '@gate/' + quote(cell.name, safe='') + '/'
        while any(name.startswith(prefix) for name in module.get('netnames', {})) or any(
                name.startswith(prefix) for name in module['cells']):
            prefix = '_' + prefix
        for name, data in gates.get('cells', {}).items():
            gate = deepcopy(data)
            gate.setdefault('attributes', {})['cross_probe_origin'] = cell.id
            gate['connections'] = {pin: [wire(bit) for bit in bits]
                                   for pin, bits in gate['connections'].items()}
            module['cells'][prefix + name] = gate
        # Explicit interface buffers preserve port positions, tied pins, constants,
        # optimized aliases, bus offsets and the original parent wiring.
        bridges = set()
        for pin, port in gates['ports'].items():
            outer_bits = original['connections'][pin]
            if len(outer_bits) != len(port['bits']):
                raise ValueError(f'Synthesis changed the width of port {pin}')
            for position, (outer, inner) in enumerate(zip(outer_bits, port['bits'])):
                inner = wire(inner)
                source, target = (outer, inner) if port['direction'] == 'input' else (inner, outer)
                if source == target or (source, target) in bridges:
                    continue
                if not isinstance(target, int):
                    # A constant output is already represented on its parent signal.
                    continue
                bridges.add((source, target))
                module['cells'][f'{prefix}port/{pin}/{position}'] = {
                    'type': '$_BUF_', 'parameters': {},
                    'attributes': {'cross_probe_origin': cell.id},
                    'port_directions': {'A': 'input', 'Y': 'output'},
                    'connections': {'A': [source], 'Y': [target]},
                }
        netnames = module.setdefault('netnames', {})
        signals = []
        for bit in mapping.values():
            name = f'{prefix}wire/{bit}'
            netnames[name] = {'hide_name': 1, 'bits': [bit],
                             'attributes': {'cross_probe_origin': cell.id}}
            signals.append(f'{path}.{name}')
        return signals

    def _rebuild(self, graph, active):
        """Replay navigation against the new view, then commit it atomically.

        Structural requests survive collapse/re-expansion; requests into a removed
        gate or submodule are skipped while that representation is unavailable.
        Replaying avoids stale topology and bit-expansion caches after a switch.
        """
        index, generated = self._effective_index(active)
        engine = TraceEngine(index)
        try:
            index.signal_by_id(graph.root_selection.signal_id)
        except ValueError as exc:
            raise ValueError('Cannot expand a cell containing the trace root; '
                             'start from a signal outside that cell') from exc
        rebuilt = engine.start_trace(graph.root_selection, graph.direction)
        for selection, direction in graph.trace_requests:
            try:
                signal = index.signal_by_id(selection.signal_id)
            except ValueError:
                continue
            rebuilt.register_signal(signal)
            engine.expand(rebuilt, selection, direction)
            engine._drain_queue(rebuilt)
        # Materialize the entire selected gate network, including disconnected
        # pins, rather than only the gates on the current navigation branch.
        for signal_id in generated:
            signal = index.signal_by_id(signal_id)
            rebuilt.register_signal(signal)
            for direction in ('forward', 'backward'):
                engine.expand(rebuilt, TraceSelection(signal_id), direction)
                engine._drain_queue(rebuilt)
        rebuilt.trace_requests = dict(graph.trace_requests)
        rebuilt.trace_engine = engine
        rebuilt.gate_view = self
        graph.__dict__.update(rebuilt.__dict__)
