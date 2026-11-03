"""Build instance-qualified symbols, occurrences, operations and dependencies."""
import hashlib
import json
from pathlib import Path
from .rtl_model import address, contains, location, walk


class SourceIndex:
    def __init__(self, data, source_base):
        self.base = Path(source_base).resolve()
        self.symbols, self.operations, self.instances = {}, {}, {}
        self.occurrences, self.edges, self.diagnostics = [], [], []
        self._objects = {str(n['addr']): n for n in walk(data) if 'addr' in n}
        self._maps = {}
        self._bodies = {}
        self._occurrence_keys = set()
        design = data.get('design', data)
        if design.get('kind') != 'Root':
            raise ValueError('Expected a source-aware Slang AST with a Root design')
        pending = [(n, '', frozenset()) for n in design.get('members', []) if n.get('kind') == 'Instance']
        while pending:
            instance, parent, ancestors = pending.pop(0)
            path = '.'.join(filter(None, (parent, instance['name'])))
            body = instance.get('body')
            if isinstance(body, str):
                body = self._objects.get(address(body))
            if not isinstance(body, dict):
                raise ValueError(f'Missing serialized instance body: {path}')
            body_id = str(body.get('addr'))
            if body_id in ancestors:
                raise ValueError(f'Recursive instance body: {path}')
            self.instances[path] = dict(id=path, parent=parent, module=body.get('name'),
                                        source=location(instance, self.base))
            self._bodies[path] = body
            self._maps[path] = {}
            members = []
            scoped = [(n, '') for n in body.get('members', [])]
            while scoped:
                node, scope = scoped.pop(0)
                kind, name = node.get('kind'), node.get('name', '')
                if kind == 'Instance':
                    if scope:
                        self.diagnostics.append(dict(kind='unsupported_scoped_instance', instance=path, scope=scope))
                        continue
                    pending.append((node, '.'.join(filter(None, (path, scope))), ancestors | {body_id}))
                    continue
                if kind in {'GenerateBlock', 'StatementBlock'}:
                    child_scope = '.'.join(filter(None, (scope, name)))
                    scoped.extend((n, child_scope) for n in node.get('members', []))
                    continue
                members.append((node, scope))
                if kind in {'Variable', 'Net', 'Parameter'}:
                    sid = '.'.join(filter(None, (path, scope, name)))
                    self._maps[path][str(node['addr'])] = sid
                    self.symbols[sid] = dict(id=sid, name=name, instance=path, scope=scope,
                                            kind=kind, type=node.get('type'),
                                            source=location(node, self.base, name))
                    self._occurrence(sid, node, path, 'declaration')
            self._bodies[path] = members
        # All declarations must exist before expressions and cross-instance ports.
        for path, members in self._bodies.items():
            for node, scope in members:
                if node.get('kind') == 'Port':
                    sid = self._maps[path].get(address(node.get('internalSymbol')))
                    if sid:
                        self.symbols[sid]['direction'] = node.get('direction')
                elif node.get('kind') in {'ProceduralBlock', 'ContinuousAssign'}:
                    self._statements(node, path)
                elif node.get('kind') in {'Variable', 'Net'} and node.get('initializer'):
                    sid = self._maps[path].get(str(node['addr']))
                    self._operation(path, 'initializer', node['initializer'], [sid],
                                    node['initializer'], [], [], False)
                elif node.get('kind') not in {'Variable', 'Net', 'Parameter', 'Port', 'EmptyMember'}:
                    self.diagnostics.append(dict(kind='unsupported_member', ast_kind=node.get('kind'),
                                                 instance=path, source=location(node, self.base)))
        # Rewalk the expanded hierarchy, including shared instance bodies.
        pending = [(n, '') for n in design.get('members', []) if n.get('kind') == 'Instance']
        while pending:
            instance, parent = pending.pop(0)
            path = '.'.join(filter(None, (parent, instance['name'])))
            if parent:
                self._ports(instance, parent, path)
            # Instance members are handled separately because scoped discovery excludes them.
            body = instance.get('body')
            if isinstance(body, str): body = self._objects[address(body)]
            for node in body.get('members', []):
                if node.get('kind') == 'Instance': pending.append((node, path))
        if not self.symbols:
            raise ValueError('No RTL symbols found in Slang AST')
        # Materialized hierarchy information and graph only; release raw address lookup.
        self._objects.clear()
        self._bodies.clear()
        self._maps.clear()

    @classmethod
    def from_file(cls, path, source_base=None):
        path = Path(path).resolve()
        metadata = path.with_suffix('.context.json')
        if metadata.is_file():
            context = json.loads(metadata.read_text(encoding='utf-8'))
            if context.get('ast_hash') and hashlib.sha256(path.read_bytes()).hexdigest() != context['ast_hash']:
                raise ValueError('AST and context do not match; regenerate AST')
            if source_base is None: source_base = context['source_base']
            for file, digest in context.get('source_hashes', {}).items():
                p = Path(file)
                if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                    raise ValueError(f'RTL changed since AST export; regenerate AST: {file}')
        if source_base is None:
            raise ValueError('Provide source_base (Slang compilation cwd) for an AST without context metadata')
        with path.open(encoding='utf-8') as stream:
            return cls(json.load(stream), source_base)

    def _symbol(self, node, path):
        ref = node.get('symbol', '')
        sid = self._maps[path].get(address(ref))
        if not sid:
            self.diagnostics.append(dict(kind='unresolved_symbol', instance=path, reference=ref,
                                         source=location(node, self.base)))
        return sid

    def _occurrence(self, sid, node, path, role, operation=None):
        loc = location(node, self.base, self.symbols.get(sid, {}).get('name', ''))
        if not sid or not loc: return
        record = dict(symbol=sid, instance=path, role=role, operation=operation, source=loc)
        key = (sid, path, role, operation, tuple(loc.items()))
        if key not in self._occurrence_keys:
            self._occurrence_keys.add(key)
            record['id'] = f'occ:{len(self.occurrences)}'
            self.occurrences.append(record)

    def _references(self, expr, path, role, operation):
        result = set()
        for node in walk(expr):
            if node.get('kind') in {'Call', 'Assignment', 'NewClass', 'NewArray', 'UnaryAssignment'}:
                self.diagnostics.append(dict(kind='unsupported_expression_semantics', ast_kind=node['kind'],
                                             instance=path, source=location(node, self.base)))
            if node.get('kind') in {'NamedValue', 'HierarchicalValue'}:
                sid = self._symbol(node, path)
                if sid:
                    result.add(sid)
                    self._occurrence(sid, node, path, role, operation)
        return result

    def _lvalues(self, expr, path):
        kind = expr.get('kind')
        if kind in {'NamedValue', 'HierarchicalValue'}:
            sid = self._symbol(expr, path)
            return [sid] if sid else []
        if kind in {'ElementSelect', 'RangeSelect', 'MemberAccess', 'Conversion'}:
            return self._lvalues(expr.get('value', expr.get('operand', {})), path)
        if kind == 'Concatenation':
            return [sid for item in expr.get('operands', []) for sid in self._lvalues(item, path)]
        self.diagnostics.append(dict(kind='unsupported_lvalue', ast_kind=kind, instance=path,
                                     source=location(expr, self.base)))
        return []

    def _operation(self, path, kind, node, targets, rhs, controls, timing, sequential, lhs=None):
        if not targets: return
        oid = f'op:{path}:{len(self.operations)}'
        op = dict(id=oid, instance=path, kind=kind, sequential=sequential,
                  source=location(node, self.base), expression=rhs.get('kind'),
                  operator=rhs.get('op'), constant=rhs.get('constant', rhs.get('value')),
                  mapping='conservative whole-symbol dependencies')
        self.operations[oid] = op
        inputs = self._references(rhs, path, 'read', oid)
        for sid in targets:
            self._edge(oid, sid, 'write', oid)
        if lhs:
            # Traverse lvalue bases separately: a[a] both writes and reads a.
            pending = [lhs]
            while pending:
                n = pending.pop()
                kind = n.get('kind')
                if kind in {'NamedValue', 'HierarchicalValue'}:
                    sid = self._symbol(n, path)
                    if sid: self._occurrence(sid, n, path, 'write', oid)
                elif kind == 'Concatenation':
                    pending.extend(n.get('operands', []))
                else:
                    base = n.get('value', n.get('operand'))
                    if isinstance(base, dict): pending.append(base)
                    for key in ('selector', 'left', 'right'):
                        for sid in self._references(n.get(key), path, 'selector', oid):
                            self._edge(sid, oid, 'selector', oid)
        for sid in inputs: self._edge(sid, oid, 'data', oid)
        for control in controls:
            for sid in self._references(control, path, 'control', oid): self._edge(sid, oid, 'control', oid)
        for event in timing:
            for sid in self._references(event, path, 'event', oid): self._edge(sid, oid, 'event', oid)

    def _edge(self, source, target, kind, operation):
        record = dict(source=source, target=target, kind=kind, operation=operation)
        if record not in self.edges: self.edges.append(record)

    def _statements(self, root, path):
        pending = [(root, [], [], False)]
        while pending:
            node, controls, timing, sequential = pending.pop()
            if isinstance(node, list):
                pending.extend((n, controls, timing, sequential) for n in reversed(node)); continue
            if not isinstance(node, dict): continue
            kind = node.get('kind')
            if kind == 'ProceduralBlock':
                procedure = node.get('procedureKind')
                if procedure in {'Initial', 'Final'}:
                    self.diagnostics.append(dict(kind='unsupported_procedure', ast_kind=procedure,
                                                 instance=path, source=location(node, self.base)))
                    continue
                pending.append((node.get('body'), controls, timing, procedure in {'AlwaysFF', 'AlwaysLatch'})); continue
            if kind == 'Timed':
                pending.append((node.get('stmt'), controls, timing + [node.get('timing', {})],
                                sequential or any(n.get('edge') in {'PosEdge', 'NegEdge', 'BothEdges'} for n in walk(node.get('timing'))))); continue
            if kind == 'Conditional':
                conditions = node.get('conditions', [])
                for key in ('ifTrue', 'ifFalse'):
                    pending.append((node.get(key), controls + [conditions], timing, sequential))
                continue
            if kind in {'Case', 'PatternCase'}:
                control = node.get('expr', {})
                for item in node.get('items', []):
                    pending.append((item.get('stmt'), controls + [control, item.get('expressions', [])], timing, sequential))
                pending.append((node.get('defaultCase'), controls + [control], timing, sequential)); continue
            if kind == 'Assignment':
                lhs, rhs = node.get('left', {}), node.get('right', {})
                self._operation(path, 'register' if sequential else 'assignment', node,
                                self._lvalues(lhs, path), rhs, controls, timing,
                                sequential, lhs)
                continue
            if kind in {'Block', 'List', 'ExpressionStatement', 'ContinuousAssign'}:
                for key in ('body', 'list', 'expr', 'assignment'):
                    if key in node: pending.append((node[key], controls, timing, sequential))
                continue
            if kind in {'Empty', 'EmptyStatement'}: continue
            if kind:
                self.diagnostics.append(dict(kind='unsupported_statement', ast_kind=kind,
                                             instance=path, source=location(node, self.base)))

    def _ports(self, instance, parent, child):
        for connection in instance.get('connections', []):
            port, expr = connection.get('port', {}), connection.get('expr', {})
            if not expr: continue
            sid = f"{child}.{port.get('name')}"
            if sid not in self.symbols:
                self.diagnostics.append(dict(kind='unsupported_port', instance=child, port=port.get('name'))); continue
            direction = port.get('direction')
            if direction == 'In':
                self._operation(parent, 'input_port', expr, [sid], expr, [], [], False)
            elif direction == 'Out':
                lhs = expr.get('left', expr)
                targets = self._lvalues(lhs, parent)
                if targets:
                    oid = f'op:{child}:port:{port.get("name")}'
                    self.operations[oid] = dict(id=oid, kind='output_port', instance=child,
                                               sequential=False, source=location(expr, self.base))
                    self._edge(sid, oid, 'data', oid)
                    for target in targets: self._edge(oid, target, 'write', oid)
                    self._references(lhs, parent, 'write', oid)
            else:
                self.diagnostics.append(dict(kind='unsupported_port_direction', instance=child,
                                             direction=direction, source=location(expr, self.base)))

    def select(self, file, line, column, instance=None):
        if line < 1 or column < 1: raise ValueError('Line and column must be positive and 1-based')
        matches = [o for o in self.occurrences if (instance is None or o['instance'] == instance)
                   and contains(o['source'], file, line, column)]
        if not matches: raise ValueError('No indexed signal occurrence at this location')
        size = lambda o: (o['source']['end_line'] - o['source']['line'],
                          o['source']['end_column'] - o['source']['column'])
        smallest = min(map(size, matches))
        matches = [o for o in matches if size(o) == smallest]
        choices = sorted({o['symbol'] for o in matches})
        if len(choices) != 1:
            raise ValueError('Ambiguous occurrence; provide instance: ' + ', '.join(choices))
        return dict(symbol=choices[0], occurrences=matches)

    def snapshot(self):
        return dict(symbols=list(self.symbols.values()), operations=list(self.operations.values()),
                    instances=list(self.instances.values()), occurrences=self.occurrences,
                    edges=self.edges, diagnostics=self.diagnostics)
