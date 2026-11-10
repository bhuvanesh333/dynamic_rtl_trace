"""Entry point for the independent Slang AST tracing backend."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from logger import logger
from rtl_sources import RtlSources
from rtl_trace.loading.ast_index import AstIndex
from configuration import default_yosys_executable, validate_top
from tool_environment import tool_environment


class RtlTraceAst:
    """Generate an elaborated Slang AST with RTL source locations."""

    def __init__(self, rtl_workspace, output_dir, *, top=None,
                 slang_executable=None, yosys_executable=None):
        self.top = validate_top(top)
        self.rtl_workspace = Path(rtl_workspace).resolve()
        self.output_dir = Path(output_dir).resolve()
        self.slang_executable = slang_executable
        self.yosys_executable = yosys_executable
        self.ast_path = self.output_dir / "ast_source.json"
        self.diagnostics_path = self.output_dir / "ast_source.log"

    def resolve_executable(self) -> Path:
        """Default to standalone Slang beside the configured Yosys executable."""
        if self.slang_executable is not None:
            executable = Path(self.slang_executable).resolve()
        else:
            yosys = self.yosys_executable
            if yosys is None:
                yosys = default_yosys_executable()
            executable = Path(yosys).resolve().with_name(
                "slang.exe" if os.name == "nt" else "slang")
        if not executable.is_file():
            raise FileNotFoundError(
                f"SystemVerilog Slang executable not found: {executable}; "
                "provide --slang-executable")
        return executable

    def generate(self, sources_file=None) -> Path:
        """Export AST JSON; file-list entries resolve from its containing directory."""
        executable = self.resolve_executable()
        sources = (Path(sources_file).resolve() if sources_file is not None else
                   RtlSources(self.rtl_workspace, self.output_dir).prepare())
        if not sources.is_file():
            raise FileNotFoundError(f"Source list not found: {sources}")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        environment = tool_environment(executable)

        # Publish only a successful, valid AST; failed exports retain the old JSON.
        with TemporaryDirectory(prefix="slang_ast_", dir=self.output_dir) as temporary:
            candidate = Path(temporary) / "ast.json"
            command = [str(executable), "--single-unit", "-f", str(sources),
                       "--ast-json", str(candidate), "--ast-json-source-info"]
            if self.top is not None:
                command.extend(["--top", self.top])
            with self.diagnostics_path.open("wb") as diagnostics:
                result = subprocess.run(
                    command, cwd=sources.parent, env=environment,
                    stdout=diagnostics, stderr=subprocess.STDOUT,
                )
            if result.returncode != 0 or not candidate.is_file():
                raise RuntimeError(f"Slang AST export failed; see {self.diagnostics_path}")
            # Validate export with bounded parser buffers; build the persistent
            # disk index only when the published AST is opened for tracing.
            AstIndex.validate_file(candidate)
            candidate.replace(self.ast_path)

        logger.info("Generated source-aware Slang AST: %s", self.ast_path)
        print(f"Generated AST: {self.ast_path}", flush=True)
        return self.ast_path
