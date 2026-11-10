"""Prepare a shared SystemVerilog file list for synthesis and future AST export."""
from pathlib import Path
import re

from logger import logger


class RtlSources:
    """Source discovery and file-list preparation shared by RTL frontends."""

    def __init__(self, rtl_workspace, output_dir):
        self.rtl_folder = Path(rtl_workspace).resolve()
        self.output_dir = Path(output_dir).resolve()

    def discover_files(self):
        if not self.rtl_folder.is_dir():
            raise FileNotFoundError(f"RTL folder not found: {self.rtl_folder}")
        files = list(self.rtl_folder.rglob("*.sv"))
        if not files:
            raise RuntimeError("No .sv files found")
        return files

    @staticmethod
    def root_files(files):
        """Exclude files included directly by another discovered source."""
        included = set()
        for file in files:
            text = file.read_text(encoding="utf-8", errors="strict")
            for name in re.findall(r'^\s*`include\s+"([^"]+)"', text, re.MULTILINE):
                path = (file.parent / name).resolve()
                if path.exists():
                    included.add(path)
        return [file for file in files if file.resolve() not in included]

    def include_directories(self, files):
        directories = {self.rtl_folder}
        directories.update(file.parent.resolve() for file in files)
        directories.update(file.parent.resolve() for file in self.rtl_folder.rglob("*.svh"))
        directories.update(folder.resolve() for folder in self.rtl_folder.rglob("include")
                           if folder.is_dir())
        return sorted(directories)

    def prepare(self) -> Path:
        """Write sources.f, preserving discovery order and SYNTHESIS=1."""
        files = self.discover_files()
        lines = [
            "-D SYNTHESIS=1",
            *(f'-I "{folder.as_posix()}"' for folder in self.include_directories(files)),
            *(f'"{file.as_posix()}"' for file in self.root_files(files)),
        ]
        self.output_dir.mkdir(parents=True, exist_ok=True)
        sources = self.output_dir / "sources.f"
        sources.write_text("\n".join(lines), encoding="utf-8")
        logger.info("Created: %s", sources)
        return sources
