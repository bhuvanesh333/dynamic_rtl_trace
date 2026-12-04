"""Signal lookup and one-hop RTL dependency reporting for the command line."""
from pathlib import Path
import os

from rtl_trace.indexing.semantic_index import SemanticIndex
from rtl_trace.models import SourceLocation


class RtlSignalQuery:
    def __init__(self, index: SemanticIndex, *, source_base_dir):
        self.index = index
        self.source_base_dir = Path(source_base_dir).resolve()

    def select_index(self, source_index, *, module=None, instance=None, scope=None):
        """Select the semantic signal index ID printed by a previous report."""
        signal = self.index.signal(source_index)
        self.check_selection(signal, module=module, instance=instance, scope=scope)
        return signal

    def check_selection(self, signal, *, module=None, instance=None, scope=None):
        owner = self.index.get_instance(signal.instance_path)
        if module is not None and module not in (owner.path, owner.module_name):
            raise ValueError(f"Selected source does not match module {module}")
        if instance is not None and signal.instance_path != instance:
            raise ValueError(f"Selected source does not match instance {instance}")
        if scope is not None and signal.scope != scope:
            raise ValueError(f"Selected source does not match scope {scope}")

    def path_key(self, filename, *, exported=False):
        normalized = str(filename).replace("\\", "/")
        foreign = ((os.name == "nt" and normalized.startswith("/")) or
                   (os.name != "nt" and len(normalized) > 1 and normalized[1] == ":"))
        if foreign:
            return normalized
        path = Path(normalized)
        if not path.is_absolute():
            path = (self.source_base_dir if exported else Path.cwd()) / path
        return os.path.normcase(str(path.resolve()))

    def source_matches(self, filename, line, *, column=None, module=None, instance=None, scope=None):
        """Yield every matching elaborated signal, keeping repeated instances separate."""
        requested = self.path_key(filename)
        previous_signal = None
        for signal_id, node_id, file, start, col, end, end_col in self.index.source_occurrences(line):
            if self.path_key(file, exported=True) != requested:
                continue
            if column is not None:
                if line == start and col is not None and column < col:
                    continue
                if line == end and end_col is not None and column >= end_col:
                    continue
                if start == end and end_col is None and col != column:
                    continue
            signal = self.index.signal(signal_id)
            try:
                self.check_selection(signal, module=module, instance=instance, scope=scope)
            except ValueError:
                continue
            if signal_id != previous_signal:
                yield signal
                previous_signal = signal_id

    def select_source(self, filename, line, **filters):
        """Strict single-result API; CLI reports all source_matches instead."""
        matches = self.source_matches(filename, line, **filters)
        first = next(matches, None)
        if first is None:
            raise ValueError(f"No indexed signal at {filename}:{line}:{filters.get('column', '*')}")
        if next(matches, None) is not None:
            raise ValueError("Source location has multiple instances; use source_matches() to report all")
        return first

    def select(self, module, signal_name, *, instance=None, scope=None):
        """Require an explicit instance when a module has multiple occurrences."""
        if instance is not None:
            selected = self.index.get_instance(instance)
            if module is not None and module not in (selected.path, selected.module_name):
                raise ValueError(f"Instance {instance} does not match module {module}")
        else:
            matches = list(self.index.matching_instances(module))
            if not matches:
                raise ValueError(f"RTL module/instance not found: {module}")
            if len(matches) > 1:
                paths = ", ".join(item.path for item in matches)
                raise ValueError(f"Module {module} has multiple instances: {paths}; select one with --instance")
            selected = matches[0]
        return self.index.find_signal(selected.path, signal_name, scope=scope)

    def location(self, source):
        if not source.file:
            return "unavailable in AST export"
        # Foreign-platform paths remain as exported, rather than being falsely
        # resolved against the local working directory.
        normalized = source.file.replace("\\", "/")
        foreign = ((os.name == "nt" and normalized.startswith("/")) or
                   (os.name != "nt" and len(normalized) > 1 and normalized[1] == ":"))
        if foreign:
            return f"{normalized}:{source.line or '?'}:{source.column or '?'}"
        path = Path(normalized)
        if not path.is_absolute() and not (len(normalized) > 1 and normalized[1] == ":"):
            path = self.source_base_dir / path
        path = path.resolve()
        try:
            path = path.relative_to(Path.cwd().resolve())
        except ValueError:
            pass
        return f"{path}:{source.line or '?'}:{source.column or '?'}"

    def at_line(self, assignment_id, line):
        source = self.index.assignment(assignment_id)["source"]
        return source.line is not None and source.line <= line <= (source.end_line or source.line)

    def print_report(self, signal, *, direction="backward", line=None, column=None):
        """Print declaration identity plus source locations for direct dependencies.

        At an assignment, backward queries include data and selection reads.
        Forward data tracing stops at an index/selector occurrence.
        """
        self.print_signal_header(signal)
        print(f"\n{direction.capitalize()} dependencies:")
        count = 0
        empty_note = "None found (constants or unsupported constructs)."
        edges = list(self.index.dependencies(signal.id, direction))
        selected = {edge.assignment_id for edge in edges
                    if line is not None and self.at_line(edge.assignment_id, line)}
        # Selecting a clock or condition reference keeps only that kind of use.
        role = (self.index.occurrence_role(signal.id, line, column)
                if line is not None and column is not None else None)
        if direction == "forward" and line is not None and column is not None and role is None:
            # Declaration selected: the next step is where this same signal is used,
            # not the signals those statements drive.
            count = self.print_signal_uses(signal)
            edges = []
        elif direction == "forward" and role in ("control", "event"):
            # A condition or clock reference drives nothing on its own line;
            # the assignments it guards are separate statements.
            edges = []
            empty_note = "None found (this reference only guards or clocks other statements)."
        elif direction == "forward" and role == "selection":
            edges = []
            empty_note = "None found (selection reference; no next forward data source)."
        elif selected:
            roles = ({"data", "selection"} if direction == "backward"
                     else {"data"})
            edges = [edge for edge in edges
                     if edge.assignment_id in selected and edge.role in roles]
        for edge in edges:
            count += 1
            self.print_dependency(count, edge, direction)
        if not count:
            print(empty_note)
        issues = self.index.summary()["issues"]
        if issues:
            print(f"Note: {issues} analysis issues; results may be incomplete.")

    def print_signal_header(self, signal):
        instance = self.index.get_instance(signal.instance_path)
        print(f"\nSignal: {signal.scope}.{signal.name} "
              f"({signal.direction or 'internal'}, {signal.type or 'unknown type'}, module {instance.module_name})")
        print(f"Declared at: {self.location(signal.source)}")
        print(f"Source index: {signal.id}")

    def print_signal_uses(self, signal):
        """A forward query at a declaration reports where that signal is read."""
        count = 0
        for file, line, column, role in self.index.uses(signal.id):
            count += 1
            print(f"{count}. {signal.scope}.{signal.name} ({role}, source index {signal.id})")
            self.print_next_source(signal, [SourceLocation(file, line, column)])
            print(f"   declared at: {self.location(signal.source)}")
            print(f"   used at: {self.location(SourceLocation(file, line, column))}")
        return count

    def next_source(self, signal, candidates):
        """Choose a real token resolving to this endpoint, without guessing a span."""
        for source in candidates:
            if (not source.file or source.line is None or source.column is None
                    or source.line < 1 or source.column < 1):
                continue
            filename = self.path_key(source.file, exported=True)
            matches = self.source_matches(filename, source.line, column=source.column,
                                          instance=signal.instance_path, scope=signal.scope)
            if any(match.id == signal.id for match in matches):
                return source
        return None

    def print_next_source(self, signal, candidates):
        source = self.next_source(signal, candidates)
        owner = self.index.get_instance(signal.instance_path)
        print(f"   Next source index: {signal.id}")
        print(f"   Next source: {self.location(source) if source else 'unavailable in AST export'}")
        print(f"   Next module: {owner.module_name or owner.path}")

    def print_dependency(self, number, edge, direction):
        endpoint_id = edge.source_id if direction == "backward" else edge.target_id
        endpoint = self.index.signal(endpoint_id)
        assignment = self.index.assignment(edge.assignment_id)
        print(f"{number}. {endpoint.scope}.{endpoint.name} ({edge.role}, source index {endpoint.id})")
        source = assignment["source"]
        occurrences = (self.index.occurrences_between(endpoint.id, source.line, source.end_line or source.line)
                       if source.line is not None else [])
        # A matching line number in another file is not this assignment's use.
        candidates = [SourceLocation(file, line, column) for file, line, column in occurrences
                      if source.file and self.path_key(file, exported=True)
                      == self.path_key(source.file, exported=True)]
        # Child input ports and synthetic port reads may have no token in the
        # parent expression. Their own declaration is a valid next selector.
        self.print_next_source(endpoint, [*candidates, endpoint.source])
        print(f"   declared at: {self.location(endpoint.source)}")
        for file, line, column in occurrences:
            print(f"   used at: {self.location(SourceLocation(file, line, column))}")
        print(f"   {assignment['kind']} at: {self.location(source)}")
