"""Interactive RTL driver/load tracing in the terminal, using a Slang AST."""
import argparse
import json
from pathlib import Path
from .source_index import SourceIndex
from .trace_engine import trace
from .schematic import schematic
from .navigator import choose_selection, navigate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ast', required=True, type=Path)
    parser.add_argument('--source-base', type=Path, help='Compilation cwd for older exports without context')
    parser.add_argument('--file', type=Path)
    parser.add_argument('--line', type=int)
    parser.add_argument('--column', type=int)
    parser.add_argument('--instance', '--module', dest='instance')
    parser.add_argument('--signal-name')
    parser.add_argument('--direction', choices=['forward', 'backward'], default='forward')
    parser.add_argument('--depth', type=int, default=1)
    parser.add_argument('--occurrence-only', action='store_true')
    parser.add_argument('--data-only', action='store_true')
    parser.add_argument('--include-events', action='store_true')
    parser.add_argument('--view', choices=['paths', 'graph'], default='paths')
    parser.add_argument('--output', type=Path, help='Export JSON and exit instead of interactive navigation')
    args = parser.parse_args()
    try:
        index = SourceIndex.from_file(args.ast, args.source_base)
        if any(value is not None for value in (args.file, args.line, args.column)):
            if args.file is None or args.line is None or args.column is None:
                raise ValueError('Provide --file, --line and --column together')
            if args.signal_name: raise ValueError('Use source selection or --signal-name, not both')
            selection = index.select(args.file, args.line, args.column, args.instance)
        else:
            selection = choose_selection(index, instance=args.instance, signal=args.signal_name)
        if selection is None: return
        if args.output:
            result = trace(index, selection, args.direction, depth=args.depth,
                           occurrence_only=args.occurrence_only,
                           include_control=not args.data_only, include_events=args.include_events)
            result['schematic'] = schematic(index, result)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
            print(f'Saved trace: {args.output.resolve()}')
        else:
            navigate(index, selection, args.direction, depth=args.depth,
                     occurrence_only=args.occurrence_only, include_control=not args.data_only,
                     include_events=args.include_events, view=args.view)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f'RTL trace failed: {exc}\n')
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == '__main__': main()
