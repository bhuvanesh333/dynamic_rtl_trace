"""Run the normal path CLI with snapshot capture installed only for tests."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

from trace_snapshot import capture_trace

SNAPSHOT_MARKER = '__SCHEMATIC_SNAPSHOT__'


def main():
    application = Path(sys.argv[1]).resolve()
    sys.argv = [str(application), *sys.argv[2:]]
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    sys.path.insert(0, str(application.parent))
    from rtl_netlist.cli import navigator

    print_paths = navigator.print_paths
    print_cells = navigator.print_cells
    snapshot = None

    def capture_paths(graph, current, paths):
        nonlocal snapshot
        output = io.StringIO()
        with redirect_stdout(output):
            print_paths(graph, current, paths)
        text = output.getvalue()
        print(text, end='')
        snapshot = capture_trace(graph, current, graph.direction, paths)
        snapshot['path_text'] = text.splitlines() if paths else []

    def capture_cells(parser, graph):
        cells = print_cells(parser, graph)
        # This is session state, separate from the current trace geometry.
        snapshot['cell_views'] = [
            {'number': number, 'id': cell.id, 'cell_type': cell.cell_type,
             'view': 'gate' if cell.id in graph.gate_view.active else 'structural'}
            for number, cell in enumerate(cells, 1)]
        print(SNAPSHOT_MARKER + json.dumps(snapshot))
        return cells

    with patch.object(navigator, 'print_paths', capture_paths), \
            patch.object(navigator, 'print_cells', capture_cells):
        runpy.run_path(str(application), run_name='__main__')


if __name__ == '__main__':
    main()
