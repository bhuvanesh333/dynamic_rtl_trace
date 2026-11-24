"""Entry point for netlist loading, hierarchy lookup, and explicit trace operations."""
from pathlib import Path

from rtl_netlist.loading.hierarchy_index import HierarchyIndex
from rtl_netlist.models import TraceSelection
from rtl_netlist.tracing.trace_engine import TraceEngine


class NetlistJsonParser:
    def __init__(self, netlist_data: dict, *, yosys_executable=None):
        self.hierarchy_index = HierarchyIndex(netlist_data.get('modules', {}))
        self.trace_engine = TraceEngine(self.hierarchy_index)
        self.yosys_executable = yosys_executable
        self.netlist_path = None

    @property
    def modules(self):
        return self.hierarchy_index.modules

    @property
    def hierarchy(self):
        return self.hierarchy_index.model

    @property
    def source_base_dir(self):
        return self.hierarchy_index.source_base_dir

    @source_base_dir.setter
    def source_base_dir(self, value):
        self.hierarchy_index.source_base_dir = Path(value).resolve() if value is not None else None

    @classmethod
    def from_file(cls, netlist_json_path: Path | str, cache_size=2, *, source_base_dir=None,
                  yosys_executable=None):
        from rtl_netlist.loading.ijson_loader import IjsonModuleStore
        parser = cls({'modules': IjsonModuleStore(netlist_json_path, cache_size=cache_size)},
                     yosys_executable=yosys_executable)
        parser.source_base_dir = (source_base_dir if source_base_dir is not None
                                  else Path(netlist_json_path).resolve().parent)
        parser.netlist_path = Path(netlist_json_path).resolve()
        return parser

    def close(self):
        close = getattr(self.modules, 'close', None)
        if close is not None:
            close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def build_module_hierarchy(self):
        return self.hierarchy_index.build()

    def find_modules(self, module_name, signal_name, file_path):
        return self.hierarchy_index.find(module_name, signal_name, file_path)

    def search_signal(self, instance_name, signal_name):
        return self.hierarchy_index.signal(instance_name, signal_name)

    def start_trace(self, selection: TraceSelection, direction):
        return self.trace_engine.start_trace(selection, direction)

    def trace(self, graph, selection: TraceSelection, direction=None, *, step_by_step=False):
        """Follow a whole signal or selected bits using the same entry point."""
        engine = graph.trace_engine or self.trace_engine
        paths = engine.trace(graph, selection, direction, step_by_step=step_by_step)
        graph.trace_requests[(selection, direction or graph.direction)] = None
        return paths

    def explore_signal(self, graph, selection: TraceSelection, direction=None, *, step_by_step=False):
        if selection.mode != 'signal':
            raise ValueError('explore_signal requires a signal-mode selection')
        return self.trace(graph, selection, direction, step_by_step=step_by_step)

    def trace_bits(self, graph, selection: TraceSelection, direction=None, *, step_by_step=False):
        if selection.mode != 'bit':
            raise ValueError('trace_bits requires explicit selected bits')
        return self.trace(graph, selection, direction, step_by_step=step_by_step)

    def _gate_view(self, graph):
        if graph.gate_view is None:
            from rtl_netlist.tracing.gate_view import GateView
            graph.gate_view = GateView(self.hierarchy_index, self.yosys_executable)
        return graph.gate_view

    def traversed_cells(self, graph):
        return self._gate_view(graph).traversed_cells(graph)

    def expand_cell(self, graph, cell_id):
        """Replace one traversed structural cell with its synthesized gate network."""
        return self._gate_view(graph).expand(graph, cell_id)

    def collapse_cell(self, graph, cell_id=None):
        """Restore a structural cell, or all expanded cells when cell_id is None."""
        return self._gate_view(graph).collapse(graph, cell_id)
