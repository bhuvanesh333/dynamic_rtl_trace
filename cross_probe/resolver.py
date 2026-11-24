"""Resolve source identities without conflating sibling instances or wire aliases."""
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
import re

from rtl_netlist.models import TraceSelection
from rtl_trace.models import SignalInfo, SourceLocation


def source_path(filename, base):
    value = str(filename).replace('\\', '/')
    if re.match(r'^[A-Za-z]:/', value) or value.startswith('//'):
        return PureWindowsPath(value).as_posix()
    path = Path(value)
    return str((path if path.is_absolute() else Path(base) / path).resolve())


def path_key(filename, base):
    value = source_path(filename, base)
    return value.casefold() if re.match(r'^[A-Za-z]:/', value) or value.startswith('//') else value


def source_spans(value, base):
    """Yosys src ranges can contain Windows drives and pipe-separated origins."""
    if not isinstance(value, str):
        return
    for part in value.split('|'):
        match = re.fullmatch(r'(.+):(\d+)(?:\.(\d+))?(?:-(\d+)(?:\.(\d+))?)?', part.strip())
        if not match:
            continue
        file, line, col, end, end_col = match.groups()
        if int(line) < 1 or end is not None and int(end) < int(line):
            continue
        yield SourceLocation(source_path(file, base), int(line), int(col) or None if col else None,
                             int(end) if end else None, int(end_col) or None if end_col else None)


def rtl_indices(signal):
    """Packed declaration indices in LSB-first order, matching Yosys bits arrays."""
    kind = signal.type or ''
    if '$[' in kind:
        return None
    ranges = re.findall(r'\[(-?\d+):(-?\d+)\]', kind)
    if len(ranges) == 1 and kind.count('[') == 1:
        left, right = map(int, ranges[0])
        return list(range(right, left + 1)) if left >= right else list(range(right, left - 1, -1))
    sizes = {'bit': 1, 'logic': 1, 'reg': 1, 'wire': 1, 'byte': 8, 'shortint': 16,
             'int': 32, 'integer': 32, 'longint': 64}
    name = re.sub(r'\b(?:signed|unsigned)\b', '', kind).strip()
    return list(range(sizes[name])) if name in sizes else None


def hdl_names(data):
    value = data.get('attributes', {}).get('hdlname')
    return {value, '.'.join(value.split())} if isinstance(value, str) and value else set()


@dataclass(frozen=True)
class ProbeTarget:
    selection: TraceSelection
    rtl_signal: SignalInfo
    rtl_bits: frozenset[int] | None
    mapping: str
    note: str | None = None


@dataclass(frozen=True)
class ProbeChoices:
    targets: tuple[ProbeTarget, ...]
    issues: tuple[str, ...] = ()


@dataclass(frozen=True)
class SourceReference:
    kind: str
    location: SourceLocation
    instance: str
    name: str


@dataclass(frozen=True)
class SourceResult:
    entity: str
    references: tuple[SourceReference, ...]
    notes: tuple[str, ...] = ()
    rtl_bits: tuple[int, ...] | None = None


class CrossProbeResolver:
    """Own source mapping, leaving both tracing backends and graph state independent."""

    def __init__(self, parser, query=None, *, query_factory=None, netlist_base_dir=None):
        self.parser = parser
        self._query = query
        self.query_factory = query_factory
        netlist_path = getattr(parser, 'netlist_path', None)
        self.netlist_base = Path(netlist_base_dir or (netlist_path.parent if netlist_path else
                                                    parser.source_base_dir or Path.cwd()))

    def query(self, required=False):
        if self._query is None and self.query_factory is not None:
            self._query = self.query_factory(required=required)
        if required and self._query is None:
            raise ValueError('RTL source selection requires a source-aware AST; provide --ast-file or --rerun-ast.')
        return self._query

    def from_source(self, filename, line, column, *, module=None, instance=None, scope=None, bits=None):
        if type(line) is not int or type(column) is not int or line < 1 or column < 1:
            raise ValueError('RTL line and column must be positive one-based integers')
        if bits is not None:
            try:
                high, low = bits
                valid = type(high) is int and type(low) is int and high >= low
            except (TypeError, ValueError):
                valid = False
            if not valid:
                raise ValueError('Explicit bits must be a (HIGH, LOW) integer pair with HIGH >= LOW')
            bits = (high, low)
        query = self.query(required=True)
        matches = list(query.source_selections(filename, line, column=column,
                                               module=module, instance=instance, scope=scope))
        if not matches:
            raise ValueError(f'No indexed RTL signal at {filename}:{line}:{column} with the supplied filters')
        index = self.parser.hierarchy_index
        index.ensure_built()
        targets, issues = [], []
        for match in matches:
            try:
                resolved, alias_issues = self._netlist_targets(match, query, bits)
                targets.extend(resolved)
                issues.extend(f'{match.signal.scope}.{match.signal.name}: {message}' for message in alias_issues)
            except ValueError as exc:
                issues.append(f'{match.signal.scope}.{match.signal.name}: {exc}')
        unique = {(t.rtl_signal.id, t.selection): t for t in targets}
        if not unique:
            raise ValueError('No corresponding schematic signal. ' + '; '.join(issues))
        return ProbeChoices(tuple(sorted(unique.values(), key=lambda t: (t.selection.signal_id,
                                                                         sorted(t.selection.bits), t.rtl_signal.id))),
                            tuple(issues))

    def _netlist_targets(self, match, query, override_bits):
        signal = match.signal
        index = self.parser.hierarchy_index
        owner = index.model.instances.get(signal.instance_path)
        if owner is None:
            raise ValueError('Elaborated instance is absent from this netlist; use matching AST/netlist tops and revisions')
        module = index.modules[owner.module_type]
        prefix = signal.instance_path + '.'
        scope = signal.scope[len(prefix):] + '.' if signal.scope.startswith(prefix) else ''
        name = scope + signal.name
        named = dict(module.get('ports', {}))
        named.update(module.get('netnames', {}))
        candidates = [(name, 'name')] if name in named else []
        if not candidates:
            candidates = [(n, 'hdl_alias') for n, data in named.items() if name in hdl_names(data)]
        if not candidates and signal.source.file and signal.source.line:
            wanted = path_key(signal.source.file, query.source_base_dir)
            for n, data in named.items():
                for loc in source_spans(data.get('attributes', {}).get('src'), self.netlist_base):
                    if (path_key(loc.file, self.netlist_base) == wanted and loc.line == signal.source.line
                            and (loc.column is None or signal.source.column is None or loc.column == signal.source.column)):
                        candidates.append((n, 'source_alias'))
                        break
        if not candidates:
            raise ValueError('Signal has no preserved name, HDL alias or declaration source match (possibly optimized away)')
        if override_bits is not None:
            width = override_bits[0] - override_bits[1] + 1
            maximum = max(len(index.signal(signal.instance_path, n).bit_indices) for n, _ in candidates)
            if width > maximum:
                raise ValueError('Requested bit range is larger than any matching netlist signal')
        requested = (frozenset(range(override_bits[1], override_bits[0] + 1))
                     if override_bits is not None else match.bits)
        result, errors = [], []
        for netname, kind in candidates:
            net = index.signal(signal.instance_path, netname)
            try:
                mapped = self._map_bits(signal, net, requested, exact_name=kind == 'name')
            except ValueError as exc:
                errors.append(f'{net.id}: {exc}')
                continue
            selection = TraceSelection(net.id, 'bit', mapped) if mapped is not None else TraceSelection(net.id)
            result.append(ProbeTarget(selection, signal, requested, kind,
                                      None if override_bits is not None else match.note))
        if not result:
            raise ValueError('; '.join(errors))
        # Alias ambiguity is returned to the caller, never resolved by iteration order.
        return result, errors

    @staticmethod
    def _map_bits(rtl, net, requested, *, exact_name):
        if requested is not None and ((rtl.type or '').count('[') > 1 or '$[' in (rtl.type or '')):
            raise ValueError('Exact bit mapping requires a scalar or single packed RTL dimension')
        indices = rtl_indices(rtl)
        if indices is not None and len(indices) != len(net.bit_indices):
            raise ValueError('RTL/netlist widths differ; the full RTL signal is not preserved')
        if requested is None:
            return None
        if indices is not None:
            if not requested.issubset(indices):
                raise ValueError(f'Selected RTL bits {sorted(requested)} are outside {indices}')
            mapping = dict(zip(indices, net.bit_indices))
            return frozenset(mapping[b] for b in requested)
        if exact_name and requested.issubset(net.bit_indices):
            return requested
        raise ValueError('No proven RTL-index to alias-index mapping; select a preserved signal')

    def _index(self, graph):
        return graph.trace_engine.index if graph is not None and graph.trace_engine else self.parser.hierarchy_index

    def _query_for_reverse(self, notes):
        try:
            query = self.query()
        except (OSError, ValueError, RuntimeError) as exc:
            notes.append(f'AST mapping unavailable: {exc}')
            return None
        if query is None:
            notes.append('AST unavailable; showing preserved netlist source metadata only.')
        return query

    def _rtl_symbols(self, instance, name, data, query):
        found = {}
        for candidate in sorted({name, *hdl_names(data)}):
            lookups = [(candidate, instance)]
            if '.' in candidate:
                prefix, leaf = candidate.rsplit('.', 1)
                lookups.append((leaf, instance + '.' + prefix))
            for leaf, scope in lookups:
                try:
                    rtl = query.index.find_signal(instance, leaf, scope=scope)
                except ValueError:
                    continue
                found[rtl.id] = rtl
        if not found:
            for loc in source_spans(data.get('attributes', {}).get('src'), self.netlist_base):
                if loc.column is None:
                    continue
                for match in query.source_selections(loc.file, loc.line, column=loc.column, instance=instance):
                    found[match.signal.id] = match.signal
        return list(found.values())

    @staticmethod
    def _finish(entity, refs, notes, bits=None):
        unique = dict.fromkeys(refs)
        if not unique:
            notes.append('No RTL source location is available for this entity; no source location was guessed.')
        return SourceResult(entity, tuple(unique), tuple(dict.fromkeys(notes)), bits)

    def signal_sources(self, selection, graph=None):
        index = self._index(graph)
        index.ensure_built()
        notes, refs = [], []
        try:
            net = index.signal_by_id(selection.signal_id)
        except ValueError:
            return self._finish(selection.signal_id, [], ['Constant or removed/generated signal has no preserved declaration.'])
        module = index.modules[net.module_type]
        data = module.get('netnames', {}).get(net.name, module.get('ports', {}).get(net.name, {}))
        origin = data.get('attributes', {}).get('cross_probe_origin')
        if origin:
            original = self.cell_sources(origin, graph)
            return self._finish(selection.signal_id, original.references,
                                ['Synthesis-generated signal: these locations describe its originating operation, not an exact RTL signal.', *original.notes])
        query = self._query_for_reverse(notes)
        symbols = self._rtl_symbols(net.hierarchy, net.name, data, query) if query is not None else []
        bit_maps = set()
        for signal in symbols:
            source = signal.source
            if source.file and source.line:
                refs.append(SourceReference('declaration', self._absolute(source, query.source_base_dir),
                                            signal.instance_path, signal.scope + '.' + signal.name))
            for assignment in query.index.assignments_for(signal.id):
                source = assignment['source']
                if source.file and source.line:
                    refs.append(SourceReference('assignment (' + assignment['kind'] + ')',
                                                self._absolute(source, query.source_base_dir),
                                                signal.instance_path, signal.scope + '.' + signal.name))
            if selection.mode == 'bit':
                indices = rtl_indices(signal)
                if indices is not None and len(indices) == len(net.bit_indices):
                    inverse = dict(zip(net.bit_indices, indices))
                    mapped = tuple(sorted(inverse[b] for b in selection.bits))
                    bit_maps.add(mapped)
        if len(bit_maps) > 1:
            notes.append('Aliases have different RTL bit labels; source symbol selection is ambiguous.')
        if len(symbols) > 1:
            notes.append('Multiple RTL aliases match this netlist signal; all matching source symbols are listed.')
        if not refs:
            for loc in source_spans(data.get('attributes', {}).get('src'), self.netlist_base):
                refs.append(SourceReference('signal source', loc, net.hierarchy, net.name))
        return self._finish(selection.signal_id, refs, notes,
                            next(iter(bit_maps)) if len(bit_maps) == 1 else None)

    @staticmethod
    def _absolute(source, base):
        return SourceLocation(source_path(source.file, base), source.line, source.column,
                              source.end_line, source.end_column)

    def cell_sources(self, cell_id, graph=None):
        if ':cell:' not in cell_id:
            raise ValueError('Use an instance-qualified cell ID')
        instance, name = cell_id.split(':cell:', 1)
        # Original cells remain inspectable while expanded, even after removal
        # from the effective gate module.
        original = self.parser.hierarchy_index
        original.ensure_built()
        data = None
        if instance in original.model.instances:
            module = original.modules[original.model.instances[instance].module_type]
            data = module.get('cells', {}).get(name)
        if data is None:
            index = self._index(graph)
            if instance in index.model.instances:
                module = index.modules[index.model.instances[instance].module_type]
                data = module.get('cells', {}).get(name)
        if data is None:
            raise ValueError(f'Cell not found: {cell_id}')
        attributes = data.get('attributes', {})
        origin = attributes.get('cross_probe_origin')
        if origin:
            source = self.cell_sources(origin, graph)
            return self._finish(cell_id, source.references,
                                ['Synthesis-generated cell: source operation provenance, not an exact RTL gate.', *source.notes])
        refs = [SourceReference('operation / instance', loc, instance, name)
                for loc in source_spans(attributes.get('src'), self.netlist_base)]
        notes = []
        if not refs:
            query = self._query_for_reverse(notes)
            if query is not None:
                outputs = {bit for pin, bits in data.get('connections', {}).items()
                           if data.get('port_directions', {}).get(pin) in ('output', 'inout')
                           for bit in bits if isinstance(bit, int)}
                for netname, net in module.get('netnames', {}).items():
                    if net.get('hide_name') or not outputs.intersection(net.get('bits', [])):
                        continue
                    for signal in self._rtl_symbols(instance, netname, net, query):
                        for assignment in query.index.assignments_for(signal.id):
                            src = assignment['source']
                            if src.file and src.line:
                                refs.append(SourceReference('assignment for connected output',
                                                            self._absolute(src, query.source_base_dir),
                                                            instance, signal.scope + '.' + signal.name))
                if refs:
                    notes.append('Cell source metadata is absent; these are assignments of connected output nets, not a unique operator location.')
        return self._finish(cell_id, refs, notes)
