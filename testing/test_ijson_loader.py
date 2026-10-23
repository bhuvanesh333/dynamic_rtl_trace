import json
import tempfile
import unittest
from pathlib import Path

from rtl_netlist.loading.ijson_loader import IjsonModuleStore
from rtl_netlist import NetlistJsonParser


def module():
    return {
        "netnames": {"a": {"bits": [2, 3]}, "b": {"bits": [4, 5]},
                     "y": {"bits": [6, 7]}},
        "cells": {"op": {"type": "$and",
                         "port_directions": {"A": "input", "B": "input", "Y": "output"},
                         "connections": {"A": [2, 3], "B": [4, 5], "Y": [6, 7]}}},
    }


class IjsonLoaderTest(unittest.TestCase):
    def test_lazy_cache_hierarchy_and_trace_match_memory_parser(self):
        child = module()
        child["attributes"] = {"src": "child.sv:1.1"}
        child["ports"] = {name: {**data, "direction": "output" if name == "y" else "input"}
                          for name, data in child["netnames"].items()}
        top = {
            "netnames": {"i": {"bits": [20, 21]}, "o": {"bits": [22, 23]}},
            "cells": {"u.with.dot": {"type": "child.with.dot",
                                     "port_directions": {"a": "input", "b": "input", "y": "output"},
                                     "connections": {"a": [20, 21], "b": ["0", "0"], "y": [22, 23]}}},
        }
        data = {"modules": {"top": top, "child.with.dot": child, "unused": module()}}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "netlist.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with NetlistJsonParser.from_file(path, cache_size=1) as parser:
                store = parser.modules
                self.assertEqual(len(store._cache), 0)
                parser.build_module_hierarchy()
                self.assertEqual(len(store._cache), 0)
                self.assertEqual(store.metadata["top"]["cell_types"],
                                 [("u.with.dot", "child.with.dot")])
                self.assertEqual(store.metadata["child.with.dot"]["cell_types"], [])
                self.assertEqual(store["top"], top)
                self.assertEqual(store["child.with.dot"], child)
                self.assertEqual(list(store._cache), ["child.with.dot"])
                self.assertIn("top", store)
                self.assertEqual(list(store._cache), ["child.with.dot"])
                memory = NetlistJsonParser(data)
                for bit in (None, 1):
                    selection = None if bit is None else (bit, bit)
                    actual = parser.start("top.u.with.dot", "y", "backward", selection)
                    expected = memory.start("top.u.with.dot", "y", "backward", selection)
                    for p, g in ((parser, actual), (memory, expected)):
                        p.expand_signal("top.u.with.dot", "a", g, "backward",
                                        "top.u.with.dot.a", active_bits={0, 1} if bit is None else {bit})
                    self.assertEqual(actual.edges, expected.edges)
                    self.assertEqual(actual.model.signals, expected.model.signals)
                    self.assertIn("top.i", actual.model.signals)
                disk_path = store._paths["top"]
            self.assertTrue(disk_path.exists())  # Persistent cache survives close().
            with self.assertRaises(RuntimeError):
                store["top"]

    def test_invalid_json_does_not_return_partial_store(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.json"
            path.write_text('{"modules":{"top":{}}', encoding="utf-8")
            with self.assertRaises(ValueError):
                IjsonModuleStore(path)


if __name__ == "__main__":
    unittest.main()
