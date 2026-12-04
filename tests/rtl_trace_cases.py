"""Small Slang-shaped ASTs for hierarchy and dependency regression checks."""


def declaration(name, address, kind='Variable'):
    return dict(name=name, addr=address, kind=kind, type='logic',
                source_file='example.sv', source_line=1, source_column=1)


def reference(address, name):
    return dict(kind='NamedValue', symbol=f'{address} {name}', type='logic',
                source_file_start='example.sv', source_line_start=4,
                source_column_start=1, source_line_end=4, source_column_end=2)


def assignment(left, right, **fields):
    return dict(kind='Assignment', left=left, right=right, **fields)


def instance(name, body, connections=None):
    return dict(kind='Instance', name=name, body=body, connections=connections or [])


def body(address, name, members):
    return dict(kind='InstanceBody', addr=address, name=name,
                definition=f'{address + 1} {name}', members=members)


def document(members):
    return dict(design=dict(kind='Root', members=members))


def hierarchy_case():
    shared = body(100, 'leaf', [declaration('a', 110), declaration('q', 120),
        dict(kind='ContinuousAssign', assignment=assignment(reference(120, 'q'), reference(110, 'a'))) ])
    ports = [dict(kind='Port', name='a', addr=111, internalSymbol='110 a', direction='In'),
             dict(kind='Port', name='q', addr=121, internalSymbol='120 q', direction='Out')]
    shared['members'][:0] = ports
    # The second instance references the first body but carries its own port IDs.
    connection = dict(port=dict(kind='Port', name='a', addr=211,
        internalSymbol='210 a', direction='In'), expr=reference(10, 'input_signal'))
    members = [declaration('input_signal', 10), instance('first', shared),
        instance('second', '100 leaf', [connection]),
        dict(kind='GenerateBlockArray', name='g', loopVariable='500 i', members=[
            dict(kind='GenerateBlock', members=[dict(kind='Parameter', name='i', value='1'),
                instance('u', '100 leaf')])]),
        dict(kind='InstanceArray', name='arr', range='[3:2]', members=[
            instance('', '100 leaf'), instance('', '100 leaf')]),
        dict(kind='GenerateBlock', name='unused', isUninstantiated=True,
             members=[declaration('ignored', 900)]),
        instance('missing', '999 absent')]
    return document([instance('top', body(1, 'top', members))])


def expressions_case():
    a, b, select, q, r = [reference(addr, name) for addr, name in
                         [(10, 'a'), (20, 'b'), (30, 'select'), (40, 'q'), (50, 'r')]]
    ternary = dict(kind='ConditionalOp', conditions=[select], left=a, right=b)
    statements = [
        assignment(q, ternary),
        assignment(dict(kind='ElementSelect', value=r, selector=select), a),
        assignment(dict(kind='Concatenation', operands=[q, r]), b),
        assignment(q, a, op='Add'),
        assignment(q, dict(kind='IntegerLiteral', value="1'b0")),
        assignment(q, dict(kind='Call', arguments=[a])),
        dict(kind='Case', expr=select, items=[assignment(q, b)]),
        assignment(r, dict(kind='HierarchicalValue', symbol='10 a')),
        assignment(q, reference(999, 'unresolved')),
    ]
    members = [declaration(name, addr) for addr, name in
               [(10, 'a'), (20, 'b'), (30, 'select'), (40, 'q'), (50, 'r')]]
    members.append(dict(kind='ProceduralBlock', body=dict(kind='Block', body=statements)))
    return document([instance('top', body(1, 'top', members))])


def selection_case(kind='ElementSelect', data_index=False):
    def at(address, name, column):
        return {**reference(address, name), 'source_column_start': column,
                'source_column_end': column + len(name)}

    bus = at(10, 'bus', 27)
    index = at(20, 'bit_index', 31)
    expression = dict(kind=kind, value=bus)
    if kind == 'ElementSelect':
        expression['selector'] = index
    else:
        expression.update(selectionKind='IndexedUp', left=index,
                          right=dict(kind='IntegerLiteral', value='4'))
    if data_index:
        expression = dict(kind='BinaryOp', op='Add',
                          left=at(20, 'bit_index', 45), right=expression)
    write = assignment(at(30, 'selected_bit', 5), expression,
                       source_file_start='example.sv', source_line_start=4,
                       source_column_start=5, source_line_end=4, source_column_end=60)
    members = [declaration('bus', 10), declaration('bit_index', 20),
               declaration('selected_bit', 30),
               dict(kind='ContinuousAssign', assignment=write)]
    return document([instance('top', body(1, 'top', members))])
