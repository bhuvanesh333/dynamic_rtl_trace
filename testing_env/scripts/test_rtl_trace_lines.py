"""Check that RTL source-location queries report the exact dependency source lines.

Uses the DFF example AST (Design/test_designs/sequential/DFF) and parses the
printed report, so the test covers what the user sees on the console.
"""
from contextlib import redirect_stdout
import io
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from rtl_trace import AstIndex, RtlSignalQuery  # noqa: E402

AST = ROOT / "Design/test_designs/sequential/DFF/yosys_file/ast_source.json"
SOURCE = ROOT / "Design/test_designs/sequential/DFF/rtl/dff.sv"


def run_report(line, column, direction, module=None):
    out = io.StringIO()
    with AstIndex.from_file(AST) as ast:
        index = ast.build_semantic_index()
        query = RtlSignalQuery(index, source_base_dir=AST.parent)
        with redirect_stdout(out):
            for signal in query.source_matches(str(SOURCE), line, column=column, module=module):
                query.print_report(signal, direction=direction, line=line)
    return out.getvalue()


def position(text):
    return re.search(r":(\d+:\d+)\s*$", text).group(1)


def parse(report):
    """Return (selected signal, [(signal, role, declared, [used], via kind, via)])."""
    selected = re.search(r"^Signal: (\S+)", report, re.M).group(1)
    dependencies = []
    for line in report.splitlines():
        head = re.match(r"\d+\. (\S+) \((\w+), source index \d+\)", line)
        if head:
            dependencies.append([head.group(1), head.group(2), None, [], None, None])
        elif dependencies and line.strip().startswith("declared at:"):
            dependencies[-1][2] = position(line)
        elif dependencies and line.strip().startswith("used at:"):
            dependencies[-1][3].append(position(line))
        elif dependencies and re.match(r"\s+(assignment|port_input|port_output) at:", line):
            dependencies[-1][4] = line.split()[0]
            dependencies[-1][5] = position(line)
    return selected, [tuple(item) for item in dependencies]


class RtlTraceLineTests(unittest.TestCase):
    def check(self, line, column, direction, module, signal, expected):
        selected, dependencies = parse(run_report(line, column, direction, module))
        self.assertEqual(selected, signal)
        self.assertEqual(dependencies, expected)

    def test_register_backward_from_target(self):
        # q <= a;   (14:13 is q) -> a, used at 14:18; no control/event noise.
        self.check(14, 13, "backward", "dff_example", "top_module_dff.u_dff.q",
                   [("top_module_dff.u_dff.a", "data", "6:24", ["14:18"], "assignment", "14:13")])

    def test_register_backward_from_source(self):
        # 14:18 is a -> driven by the parent port connection .a(a) at 31:12.
        self.check(14, 18, "backward", "dff_example", "top_module_dff.u_dff.a",
                   [("top_module_dff.a", "data", "21:24", ["31:12"], "port_input", "31:12")])

    def test_port_connection_forward(self):
        # .a(a) at 31:12 is the parent a -> child a.
        self.check(31, 12, "forward", "top_module_dff", "top_module_dff.a",
                   [("top_module_dff.u_dff.a", "data", "6:24", [], "port_input", "31:12")])

    def test_port_output_backward(self):
        # assign out = q; (35:12 is out) -> q, used at 35:18.
        self.check(35, 12, "backward", "top_module_dff", "top_module_dff.out",
                   [("top_module_dff.q", "data", "25:17", ["35:18"], "assignment", "35:12")])

    def test_assign_forward(self):
        # 35:18 is q -> loads out at 35:12.
        self.check(35, 18, "forward", "top_module_dff", "top_module_dff.q",
                   [("top_module_dff.out", "data", "22:24", ["35:12"], "assignment", "35:12")])

    def test_child_output_to_parent_backward(self):
        # .q(q) at 32:12 connects u_dff.q to top q.
        self.check(32, 12, "backward", "top_module_dff", "top_module_dff.q",
                   [("top_module_dff.u_dff.q", "data", "7:24", [], "port_output", "32:12")])

    def test_constant_assignment_has_no_dependency(self):
        # q <= 4'b0000; -> constant only.
        _, dependencies = parse(run_report(12, 13, "backward", "dff_example"))
        self.assertEqual(dependencies, [])

    def test_wrong_module_filter_finds_nothing(self):
        self.assertEqual(run_report(14, 13, "backward", "top_module_dff"), "")


if __name__ == "__main__":
    unittest.main()
