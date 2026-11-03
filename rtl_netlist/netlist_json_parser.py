"""Entry point for netlist loading, hierarchy lookup, and explicit trace operations."""
from pathlib import Path

from rtl_netlist.loading.hierarchy_index import HierarchyIndex
from rtl_netlist.models import TraceSelection
from rtl_netlist.tracing.trace_engine import TraceEngine


class NetlistJsonParser:
    def __init__(self, netlist_data: dict):
        self.hierarchy_index = HierarchyIndex(netlist_data.get('modules', {}))
        self.trace_engine = TraceEngine(self.hierarchy_index)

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
    def from_file(cls, netlist_json_path: Path | str, cache_size=2, *, source_base_dir=None):
        from rtl_netlist.loading.ijson_loader import IjsonModuleStore
        parser = cls({'modules': IjsonModuleStore(netlist_json_path, cache_size=cache_size)})
        parser.source_base_dir = (source_base_dir if source_base_dir is not None
                                  else Path(netlist_json_path).resolve().parent)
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

    def start_trace(self, selection: TraceSelection, direction, *, observer=None):
        return self.trace_engine.start_trace(selection, direction, observer=observer)

    def trace(self, graph, selection: TraceSelection, direction=None, *, step_by_step=False):
        """Follow a whole signal or selected bits using the same entry point."""
        return self.trace_engine.trace(graph, selection, direction, step_by_step=step_by_step)

    def explore_signal(self, graph, selection: TraceSelection, direction=None, *, step_by_step=False):
        return self.trace_engine.explore_signal(graph, selection, direction, step_by_step=step_by_step)

    def trace_bits(self, graph, selection: TraceSelection, direction=None, *, step_by_step=False):
        return self.trace_engine.trace_bits(graph, selection, direction, step_by_step=step_by_step)
