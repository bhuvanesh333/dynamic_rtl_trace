"""Public API for loading netlists and tracing signal connectivity."""
from rtl_netlist.models import TraceSelection
from rtl_netlist.netlist_json_parser import NetlistJsonParser

__all__ = ["NetlistJsonParser", "TraceSelection"]
