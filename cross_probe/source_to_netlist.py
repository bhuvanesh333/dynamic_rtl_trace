"""Map RTL signal identities to netlist signals without comparing numeric IDs.

Instance ownership is mandatory: a same-name signal in another instance is never
an acceptable fallback. Scope names and netname hdlname metadata handle generated
scopes and preserved renames. Exported declaration locations reject conflicting
matches when source metadata is available.
"""
from dataclasses import dataclass
import os
from pathlib import Path
import re

from rtl_trace.models import SignalInfo


def source_path_key(filename, base_directory):
    """Resolve export-relative filenames while preserving foreign absolute paths."""
    normalized = str(filename).replace('\\', '/')
    foreign = ((os.name == 'nt' and normalized.startswith('/')) or
               (os.name != 'nt' and len(normalized) > 1 and normalized[1] == ':'))
    if foreign:
        return normalized
    path = Path(normalized)
    if not path.is_absolute():
        path = Path(base_directory) / path
    return os.path.normcase(str(path.resolve()))


def exported_name(rtl_path):
    """AST paths quote escaped identifiers (\\a.b ); Yosys keys store a.b."""
    return re.sub(r'\\(\S+)\s', r'\1', rtl_path)


@dataclass(frozen=True)
class RtlSourceSelection:
    """Plain source identity; safe to use after the SQLite AST index is closed."""

    signal: SignalInfo
    module_name: str | None
    declaration_file: str | None


class SourceToNetlistMapper:
    def __init__(self, parser, *, source_base_dir):
        self.parser = parser
        self.source_base_dir = Path(source_base_dir)

    def resolve(self, selection):
        signal = selection.signal
        hierarchy = self.parser.hierarchy_index
        hierarchy.ensure_built()
        instance_path = exported_name(signal.instance_path)
        instance = hierarchy.model.instances.get(instance_path)
        if instance is None:
            raise ValueError(
                f"No netlist instance for RTL instance {signal.instance_path}; "
                "regenerate AST and netlist with the same RTL and top")

        if selection.module_name not in (instance.rtl_module_name, instance.module_type):
            raise ValueError(
                f"RTL/netlist module mismatch at {instance_path}: "
                f"{selection.module_name} vs {instance.rtl_module_name}; regenerate both exports")

        relative_name = self.scoped_name(signal)
        module = self.parser.modules[instance.module_type]
        candidates = self.matching_names(module, relative_name)
        matches = []
        conflicting = []
        for name in candidates:
            data = module.get('netnames', {}).get(name, module.get('ports', {}).get(name))
            source = data.get('attributes', {}).get('src')
            if source and selection.declaration_file and not self.matches_declaration(source, selection):
                conflicting.append(name)
            else:
                matches.append(name)

        if not matches:
            detail = ('declaration locations differ; regenerate AST and netlist together'
                      if conflicting else 'signal may be absent or its source name was not preserved')
            raise ValueError(f"No matching netlist signal for {signal.scope}.{signal.name}: {detail}")
        if len(matches) > 1:
            raise ValueError(
                f"Ambiguous netlist mapping for {signal.scope}.{signal.name}: {', '.join(matches)}")
        return self.parser.search_signal(instance_path, matches[0])

    @staticmethod
    def scoped_name(signal):
        """Keep a generated local q distinct from the module's unscoped q."""
        if signal.scope == signal.instance_path:
            relative_scope = ''
        elif signal.scope.startswith(signal.instance_path + '.'):
            relative_scope = signal.scope[len(signal.instance_path) + 1:] + '.'
        else:
            raise ValueError(f"Signal scope {signal.scope} is outside instance {signal.instance_path}")
        return exported_name(relative_scope) + signal.name

    @staticmethod
    def matching_names(module, relative_name):
        names = dict.fromkeys([*module.get('netnames', {}), *module.get('ports', {})])
        candidates = []
        for name in names:
            data = module.get('netnames', {}).get(name, module.get('ports', {}).get(name))
            hdlname = data.get('attributes', {}).get('hdlname', '')
            # Yosys can encode HDL scope components separated by spaces.
            original_name = '.'.join(hdlname.split()) if isinstance(hdlname, str) else ''
            if name == relative_name or original_name == relative_name:
                candidates.append(name)
        return candidates

    def matches_declaration(self, exported_source, selection):
        declaration = selection.signal.source
        for span in exported_source.split('|'):
            match = re.match(r'^(.*?):(\d+)(?:\.(\d+))?(?:-|$)', span.strip())
            if match is None:
                continue
            file, line, column = match.groups()
            if source_path_key(file, self.source_base_dir) != selection.declaration_file:
                continue
            if declaration.line is not None and int(line) != declaration.line:
                continue
            if declaration.column is not None and column is not None and int(column) != declaration.column:
                continue
            return True
        return False
