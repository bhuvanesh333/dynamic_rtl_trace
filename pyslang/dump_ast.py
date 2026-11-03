"""Export the standalone SystemVerilog Slang AST with source information."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


PROJECT = Path(__file__).resolve().parents[1]


def dump_source_ast(slang_executable, sources, output=None, *, top=None):
    """Export the standalone SystemVerilog Slang AST with source information."""
    executable = Path(slang_executable).resolve()
    sources = Path(sources).resolve()
    output = Path(output).resolve() if output else sources.parent / "ast_source.json"
    if not executable.is_file():
        raise FileNotFoundError(f"SystemVerilog Slang executable not found: {executable}")
    if not sources.is_file():
        raise FileNotFoundError(f"Source list not found: {sources}")
    if output in {sources, executable}:
        raise ValueError("Output must not overwrite the source list or executable")
    output.parent.mkdir(parents=True, exist_ok=True)
    diagnostics = output.with_suffix(".log")
    context_file = output.with_suffix(".context.json")
    if output == diagnostics or sources in {diagnostics, context_file}:
        raise ValueError("Output, diagnostics, context and source list paths must be distinct")
    # Publish only a complete successful export; retain earlier valid output on failure.
    from tempfile import TemporaryDirectory
    environment = os.environ.copy()
    suite = executable.parent.parent
    environment["YOSYSHQ_ROOT"] = str(suite) + os.sep
    environment["PATH"] = os.pathsep.join(
        [str(suite / "bin"), str(suite / "lib"), environment.get("PATH", "")])
    with TemporaryDirectory(prefix="slang_ast_", dir=output.parent) as temporary:
        candidate = Path(temporary) / "ast.json"
        command = [str(executable), "--ast-json", str(candidate),
                   "--ast-json-source-info", "--single-unit", "-f", str(sources)]
        if top:
            command.extend(["--top", top])
        with diagnostics.open("wb") as stream:
            result = subprocess.run(command, cwd=sources.parent, env=environment,
                                    stdout=stream, stderr=subprocess.STDOUT, check=False)
        if result.returncode or not candidate.is_file():
            raise RuntimeError(f"Slang source AST export failed (exit {result.returncode}); see {diagnostics}")
        with candidate.open(encoding="utf-8") as stream:
            data = json.load(stream)
        source_files = {sources}
        pending = [data]
        while pending:
            node = pending.pop()
            if isinstance(node, dict):
                for key in ('source_file', 'source_file_start', 'source_file_end'):
                    if node.get(key):
                        source = Path(node[key].replace('\\', '/'))
                        source_files.add((sources.parent / source).resolve())
                pending.extend(node.values())
            elif isinstance(node, list):
                pending.extend(node)
        if output in source_files or context_file in source_files:
            raise ValueError('AST output must not overwrite an RTL source file')
        context = dict(source_base=str(sources.parent), sources=str(sources), top=top,
                       ast_hash=hashlib.sha256(candidate.read_bytes()).hexdigest(),
                       executable=str(executable),
                       source_hashes={str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                                      for p in sorted(source_files) if p.is_file()})
        candidate.replace(output)
        context_file.write_text(json.dumps(context, indent=2), encoding='utf-8')
    return output



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", required=True, type=Path, help="Existing sources.f")
    parser.add_argument("--output", type=Path, help="Default: sources.f directory / ast_source.json")
    parser.add_argument("--top")
    parser.add_argument("--slang-executable", type=Path, help="Default: slang.exe beside the configured Yosys executable")
    args = parser.parse_args()
    try:
        executable = args.slang_executable
        if executable is None:
            with (PROJECT / "data" / "input.json").open(encoding="utf-8") as stream:
                yosys = json.load(stream)["yosys"]["executable"]
            executable = Path(yosys).with_name("slang.exe" if os.name == "nt" else "slang")
        output = dump_source_ast(executable, args.sources, args.output, top=args.top)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print(f"AST dump failed: {exc}", file=sys.stderr)
        return 1
    print(f"Saved source-aware Slang AST: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
