"""Build and verify simple Level 1 RTL and review graph baselines against rules."""
import argparse
from html import escape
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from rtl_netlist import NetlistJsonParser, TraceSelection
from run_graph_tests import run_case, approve_case
from generate_test_plan import main as generate_reports

BASE = ROOT / 'testing_env'
DESIGNS = ROOT / 'Design' / 'test_designs' / 'level1'


def specifications():
    specs = []

    def add(name, category, ports, body, inputs, rule='conservative', output='y', width=4):
        specs.append(dict(name=name, category=category, ports=ports, body=body,
                          inputs=inputs, rule=rule, output=output, width=width))

    binary = 'input wire [3:0] a, b, output wire [3:0] y'
    unary = 'input wire [3:0] a, output wire [3:0] y'
    for name, op in [('and', '&'), ('or', '|'), ('xor', '^'), ('xnor', '~^')]:
        add('bitwise_' + name, 'bitwise', binary, f'assign y = a {op} b;', {'a': 4, 'b': 4}, 'lane')
    add('bitwise_not', 'bitwise', unary, 'assign y = ~a;', {'a': 4}, 'lane')
    for name, op in [('and', '&'), ('nand', '~&'), ('or', '|'), ('nor', '~|'), ('xor', '^'), ('xnor', '~^')]:
        add('reduction_' + name, 'reduction', 'input wire [3:0] a, output wire y',
            f'assign y = {op}a;', {'a': 4}, width=1)
    for name, op in [('add', '+'), ('subtract', '-'), ('multiply', '*'), ('divide', '/'), ('modulo', '%')]:
        add(name, 'arithmetic', binary, f'assign y = a {op} b;', {'a': 4, 'b': 4})
    for name, op in [('equal', '=='), ('not_equal', '!='), ('less_than', '<'),
                     ('less_equal', '<='), ('greater_than', '>'), ('greater_equal', '>=')]:
        add(name, 'comparison', 'input wire [3:0] a, b, output wire y',
            f'assign y = a {op} b;', {'a': 4, 'b': 4}, width=1)
    for name, op in [('logical_and', '&&'), ('logical_or', '||')]:
        add(name, 'logical', 'input wire [3:0] a, b, output wire y',
            f'assign y = a {op} b;', {'a': 4, 'b': 4}, width=1)
    add('logical_not', 'logical', 'input wire [3:0] a, output wire y',
        'assign y = !a;', {'a': 4}, width=1)
    for name, op in [('shift_left', '<<'), ('shift_right', '>>')]:
        add(name, 'shift', 'input wire [3:0] a, input wire [1:0] amount, output wire [3:0] y',
            f'assign y = a {op} amount;', {'a': 4, 'amount': 2})
    add('shift_arithmetic', 'shift', 'input wire signed [3:0] a, input wire [1:0] amount, output wire signed [3:0] y',
        'assign y = a >>> amount;', {'a': 4, 'amount': 2})
    add('ternary_mux', 'condition', 'input wire [3:0] a, b, input wire sel, output wire [3:0] y',
        'assign y = sel ? a : b;', {'a': 4, 'b': 4, 'sel': 1}, 'mux')
    add('if_else', 'condition', 'input wire [3:0] a, b, input wire sel, output reg [3:0] y',
        'always @* begin\n    if (sel) y = a;\n    else y = b;\nend', {'a': 4, 'b': 4, 'sel': 1}, 'mux')
    add('case_select', 'condition', 'input wire [3:0] a, b, c, input wire [1:0] sel, output reg [3:0] y',
        "always @* begin\n    case (sel)\n        2'd0: y = a;\n        2'd1: y = b;\n        default: y = c;\n    endcase\nend", {'a': 4, 'b': 4, 'c': 4, 'sel': 2})
    add('concatenate', 'wiring', 'input wire [1:0] a, b, output wire [3:0] y',
        'assign y = {a, b};', {'a': 2, 'b': 2}, 'concat')
    add('slice', 'wiring', 'input wire [3:0] a, output wire [1:0] y',
        'assign y = a[2:1];', {'a': 4}, 'slice', width=2)
    add('constant_tie', 'wiring', unary, "assign y = {2'b10, a[1:0]};", {'a': 4}, 'constant')
    add('dff', 'sequential', 'input wire clk, input wire [3:0] d, output reg [3:0] q',
        'always @(posedge clk) q <= d;', {'d': 4, 'clk': 1}, 'register', 'q')
    add('sync_reset', 'sequential', 'input wire clk, rst, input wire [3:0] d, output reg [3:0] q',
        "always @(posedge clk) begin\n    if (rst) q <= 4'b0;\n    else q <= d;\nend", {'d': 4, 'clk': 1, 'rst': 1}, 'register', 'q')
    add('async_reset', 'sequential', 'input wire clk, rst, input wire [3:0] d, output reg [3:0] q',
        "always @(posedge clk or posedge rst) begin\n    if (rst) q <= 4'b0;\n    else q <= d;\nend", {'d': 4, 'clk': 1, 'rst': 1}, 'register', 'q')
    add('register_enable', 'sequential', 'input wire clk, en, input wire [3:0] d, output reg [3:0] q',
        'always @(posedge clk) begin\n    if (en) q <= d;\nend', {'d': 4, 'clk': 1, 'en': 1}, 'register', 'q')
    add('latch', 'sequential', 'input wire en, input wire [3:0] d, output reg [3:0] q',
        'always @* begin\n    if (en) q = d;\nend', {'d': 4, 'en': 1}, 'register', 'q')
    add('counter', 'sequential', 'input wire clk, rst, en, output reg [3:0] q',
        "always @(posedge clk) begin\n    if (rst) q <= 4'b0;\n    else if (en) q <= q + 4'd1;\nend", {'clk': 1, 'rst': 1, 'en': 1}, output='q')
    add('hierarchy', 'hierarchy', binary, 'level1_child u_child (.a(a), .b(b), .y(y));',
        {'a': 4, 'b': 4}, 'lane')
    add('nested_if', 'condition', 'input wire [3:0] a, b, c, input wire sel, mode, output reg [3:0] y',
        'always @* begin\n    if (sel) begin\n        if (mode) y = a;\n        else y = b;\n    end else y = c;\nend',
        {'a':4,'b':4,'c':4,'sel':1,'mode':1})
    add('priority_if', 'condition', 'input wire [3:0] a, b, c, input wire first, second, output reg [3:0] y',
        'always @* begin\n    if (first) y = a;\n    else if (second) y = b;\n    else y = c;\nend',
        {'a':4,'b':4,'c':4,'first':1,'second':1})
    add('mixed_condition', 'condition', 'input wire [3:0] a, b, input wire enable, output wire [3:0] y',
        'assign y = (enable && (a > b)) ? a : b;', {'a':4,'b':4,'enable':1})
    add('reconvergent_fanout', 'combinational', 'input wire [3:0] a, b, c, output wire [3:0] y',
        'wire [3:0] left, right;\nassign left = a & b;\nassign right = a ^ c;\nassign y = left | right;',
        {'a':4,'b':4,'c':4}, 'lane')
    add('reverse_bits', 'wiring', unary, 'assign y = {a[0], a[1], a[2], a[3]};', {'a':4}, 'reverse')
    add('sign_extend', 'wiring', 'input wire signed [1:0] a, output wire signed [3:0] y',
        'assign y = a;', {'a':2}, 'sign_extend')
    add('variable_slice', 'wiring', 'input wire [3:0] a, input wire base, output wire [1:0] y',
        'assign y = a[base +: 2];', {'a':4,'base':1}, width=2)
    add('reset_enable', 'sequential', 'input wire clk, rst, en, input wire [1:0] d, output reg [1:0] q',
        "always @(posedge clk) begin\n    if (rst) q <= 2'b0;\n    else if (en) q <= d;\nend",
        {'d':2,'clk':1,'rst':1,'en':1}, 'register', 'q', width=2)
    add('pipeline', 'sequential', 'input wire clk, input wire [3:0] d, output reg [3:0] q',
        'reg [3:0] stage;\nalways @(posedge clk) begin\n    stage <= d;\n    q <= stage;\nend',
        {'d':4,'clk':1}, 'register', 'q')
    add('multiple_instances', 'hierarchy', 'input wire [3:0] a, b, c, output wire [3:0] y',
        'wire [3:0] left, right;\nlevel1_child first (.a(a), .b(b), .y(left));\nlevel1_child second (.a(a), .b(c), .y(right));\nassign y = left | right;',
        {'a':4,'b':4,'c':4}, 'lane')
    return specs


def build(spec, number):
    name = 'l1_' + spec['name']
    folder = DESIGNS / spec['category'] / spec['name'] / 'rtl'
    folder.mkdir(parents=True, exist_ok=True)
    source = f"// Level 1: {spec['category']} / {spec['name']}.\nmodule {name} ({spec['ports']});\n{spec['body']}\nendmodule\n"
    (folder / f'{name}.sv').write_text(source, encoding='utf-8')
    if spec['name'] in ('hierarchy', 'multiple_instances'):
        (folder / 'level1_child.sv').write_text('module level1_child(input wire [3:0] a, b, output wire [3:0] y);\nassign y = a & b;\nendmodule\n')
    test_id = f'TC{number:03d}'
    case_folder = BASE / 'cases' / test_id
    case_folder.mkdir(parents=True, exist_ok=True)
    case_file = case_folder / f'{test_id}.json'
    case = dict(test_id=test_id, title=f"Level 1: {spec['category']} / {spec['name']}",
                description='Simple structural trace test; not a functional or timing simulation.',
                arguments=dict(yosys=True, rtl_workspace=folder.relative_to(ROOT).as_posix(),
                               module=name, signal_name=spec['output'], bit_range='None', direction='backward'),
                timeout_seconds=120,
                steps=[dict(input='bits all', checkpoint='CP00', description='Initial whole-signal backward trace.'),
                       dict(input='bits 0', checkpoint='CP01', description='Trace all output bits.'),
                       dict(input='signal', checkpoint='CP02', description='Trace output bit 0.'),
                       dict(input='q', checkpoint='CP03', description='Return to whole-signal trace and quit cleanly.')])
    if case_file.exists():
        previous = json.loads(case_file.read_text())
        if not previous.get('title', '').startswith('Level 1:'):
            raise ValueError(f'Refusing to overwrite unrelated {test_id}')
    case_file.write_text(json.dumps(case, indent=2)+'\n')
    return case_file, folder.parent / 'yosys_file' / 'netlist.json', name


def leaves(parser, graph, selection, direction, input_names, module):
    """Follow every visible endpoint, with selection-based cycle termination."""
    found = {}
    pending = [selection]
    visited = set()
    while pending:
        current = pending.pop()
        if current in visited:
            continue
        visited.add(current)
        signal = graph.signal(current.signal_id)
        if signal.hierarchy == module and signal.name in input_names:
            found.setdefault(signal.name, set()).update(current.bits if current.mode == 'bit' else signal.bit_indices)
            continue
        for _, endpoint in parser.trace(graph, current, direction):
            if graph.signal(endpoint.signal_id).constant_value is None:
                pending.append(endpoint)
    return found


def expected_bits(spec, bit):
    rule = spec['rule']
    inputs = spec['inputs']
    if rule == 'lane':
        return {name: {bit} for name in inputs}
    if rule == 'mux':
        return {'a': {bit}, 'b': {bit}, 'sel': {0}}
    if rule == 'register':
        return {name: ({bit} if name == 'd' else {0}) for name in inputs}
    if rule == 'concat':
        return {'b': {bit}} if bit < 2 else {'a': {bit-2}}
    if rule == 'slice':
        return {'a': {bit+1}}
    if rule == 'constant':
        return {'a': {bit}} if bit < 2 else {}
    if rule == 'reverse':
        return {'a': {3-bit}}
    if rule == 'sign_extend':
        return {'a': {min(bit,1)}}
    return None


def verify(spec, netlist, module):
    with NetlistJsonParser.from_file(netlist) as parser:
        root = TraceSelection(module+'.'+spec['output'])
        graph = parser.start_trace(root, 'backward')
        actual = leaves(parser, graph, root, 'backward', spec['inputs'], module)
        assert set(actual) == set(spec['inputs']), ('signal inputs', actual, spec['inputs'])
        selected = TraceSelection.all_bits(graph.signal(root.signal_id))
        all_bits = leaves(parser, graph, selected, 'backward', spec['inputs'], module)
        assert set(all_bits) == set(spec['inputs']), ('all-bit inputs', all_bits)
        union = {}
        for bit in range(spec['width']):
            one = TraceSelection(root.signal_id, mode='bit', bits={bit})
            # Fresh graph checks cache independence of each single-bit trace.
            single_graph = parser.start_trace(one, 'backward')
            actual = leaves(parser, single_graph, one, 'backward', spec['inputs'], module)
            reference = expected_bits(spec, bit)
            if reference is not None:
                assert actual == reference, (f'bit {bit}', actual, reference)
            for name, bits in actual.items():
                assert bits <= set(range(spec['inputs'][name])), (name, bits)
                union.setdefault(name, set()).update(bits)
        assert union == all_bits, ('single-bit union versus all bits', union, all_bits)
        # Forward checks must independently reach the output from each input.
        for name in spec['inputs']:
            selection = TraceSelection(module+'.'+name)
            forward = parser.start_trace(selection, 'forward')
            reached = leaves(parser, forward, selection, 'forward', {spec['output']}, module)
            assert spec['output'] in reached, ('forward output unreachable', name, reached)
        if spec['category'] == 'sequential':
            assert any(c.is_sequential for c in graph.model.cells.values()), 'No sequential cell detected'
    return dict(signal_inputs=sorted(spec['inputs']), single_bits_checked=spec['width'],
                bit_rule=spec['rule'], forward_inputs_checked=len(spec['inputs']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--test-id', help='Build and check one Level 1 case, such as TC101')
    parser.add_argument('--skip-navigation', action='store_true', help='Skip forward/backward interactive navigation companions')
    args = parser.parse_args()
    valid_ids = {f'TC{n:03d}' for n, _ in enumerate(specifications(), 101)}
    if args.test_id and args.test_id not in valid_ids:
        parser.error('Unknown Level 1 test ID')
    summary = []
    for number, spec in enumerate(specifications(), 101):
        if args.test_id and args.test_id != f'TC{number:03d}':
            continue
        case_file, netlist, module = build(spec, number)
        item = dict(test_id=case_file.stem, design=spec['name'], category=spec['category'], status='NOT RUN')
        if not args.build_only:
            try:
                recorded = run_case(case_file, record=True)
                assert recorded['passed'], recorded.get('error')
                item['checks'] = verify(spec, netlist, module)
                candidate = json.loads((BASE/'results'/case_file.stem/'candidate_expected.json').read_text())
                assert len(candidate['graphs']) == 4, 'Expected four CLI checkpoints'
                states = [('signal', []), ('bit', list(range(spec['width']))), ('bit', [0]), ('signal', [])]
                for entry, (mode, bits) in zip(candidate['graphs'], states):
                    current = entry['graph']['current']
                    assert current == dict(signal=module+'.'+spec['output'], mode=mode,
                                           bits=bits, direction='backward'), ('CLI state', current)
                from verify_level1_schematic import check_case
                schematic = check_case(case_file)
                assert schematic['status']=='PASS' and schematic['candidate_verified'], schematic
                item['checks']['schematic_scenarios'] = schematic['scenarios']
                result = run_case(case_file)
                assert result['passed'], result.get('error')
                if not args.skip_navigation:
                    from run_level1_navigation import run_navigation, save_results, render_report
                    journeys=[run_navigation(case_file.stem,direction) for direction in ('forward','backward')]
                    render_report(save_results(journeys))
                    item['checks']['navigation_cases']=[j['test_id'] for j in journeys]
                item['status'] = 'PASS'
            except Exception as exc:
                item.update(status='FAIL', error=str(exc))
                result_file = BASE/'results'/case_file.stem/'result.json'
                if result_file.exists():
                    result = json.loads(result_file.read_text())
                    if result.get('passed'):
                        result.update(passed=False, error='Level 1 rule verification: '+str(exc))
                        if result.get('checkpoints'):
                            result['checkpoints'][-1]['status'] = 'FAIL'
                        result_file.write_text(json.dumps(result, indent=2)+'\n')
        summary.append(item)
        print(item['status'], case_file.stem, spec['name'], item.get('error', ''), flush=True)
    destination = BASE / 'results' / 'level1_summary.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    if args.test_id and destination.exists():
        previous = json.loads(destination.read_text())
        updates = {item['test_id']: item for item in summary}
        summary = [updates.pop(item['test_id'], item) for item in previous] + list(updates.values())
    destination.write_text(json.dumps(summary, indent=2)+'\n')
    generate_reports(['--all'])
    rows = []
    specs = {spec['name']: spec for spec in specifications()}
    for item in summary:
        spec = specs[item['design']]
        rule = spec['rule']
        coverage = ('Exact input lane rules' if rule != 'conservative' else
                    'Input dependencies and per-bit/all-bit consistency; conservative mappings')
        values = [f'<a href="{item["test_id"]}/TEST_PLAN.html">{item["test_id"]}</a>',
                  escape(item['category']), escape(item['design']),
                  str(spec['width']), escape(coverage), escape(item['status']), escape(item.get('error', ''))]
        rows.append('<tr>' + ''.join('<td>'+value+'</td>' for value in values) + '</tr>')
    plan = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>Level 1 RTL test plan</title>
<style>body{font:16px/1.6 system-ui;margin:32px;color:#172338}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccd4df;padding:10px;text-align:left}th{background:#193b65;color:white}</style>
<h1>Level 1 RTL test plan</h1>
<p>Small independent designs, generally 4-bit data. Simple synthesizable RTL only.</p>
<p>Every case checks the initial whole-signal backward trace, all output bits, output bit 0, and return to signal mode. The rule verifier follows every branch to top-level input ports, checks every output bit independently in a fresh graph, checks the union against all-bit tracing, and checks forward reachability from every input. Visited selections terminate feedback cycles.</p>
<p>Bitwise, mux data, register data, slices, concatenations, and constant lanes have independent exact lane rules. Arithmetic, comparisons, shifts, case selection, and the counter check structural dependencies and internal consistency; their bit mappings can conservatively include extra dependencies. Baselines are approved only after these checks pass.</p>
<p>This phase tests the trace tool and Yosys conversion, not simulated values, clock timing, reset waveforms, exhaustive truth tables, X/Z propagation, or formal equivalence. Memories, wide designs, complex FSMs, signed/width edge cases, and protocol designs are later-phase work.</p>
<table><thead><tr><th>Test</th><th>Category</th><th>Design</th><th>Output bits</th><th>Rule checks</th><th>Status</th><th>Error</th></tr></thead><tbody>'''
    plan += ''.join(rows) + '</tbody></table></html>'
    schematic_file=BASE/'results'/'level1_schematic_summary.json'
    if schematic_file.exists():
        audits=json.loads(schematic_file.read_text())
        audit_note=('<h2>Every-signal independent schematic audit</h2><p>'
                    +str(sum(a.get('signals',0) for a in audits))+' named signals; '
                    +str(sum(a.get('scenarios',0) for a in audits))+' signal/bit/direction scenarios; '
                    +str(sum(a['status']=='PASS' for a in audits))+'/'+str(len(audits))+' cases PASS. '
                    +'Both directions and all nonempty subsets of these small signals are checked. '
                    +'Each case report links to independent expected connections and mismatch details. '
                    +'Candidate edges and full routes are audited before approval.</p>')
        plan=plan.replace('<table>',audit_note+'<table>',1)
    (BASE/'reports'/'LEVEL1_TEST_PLAN.html').write_text(plan, encoding='utf-8')
    print(f"Level 1: {sum(i['status']=='PASS' for i in summary)}/{len(summary)} PASS", flush=True)
    return int(any(i['status']=='FAIL' for i in summary))


if __name__ == '__main__':
    raise SystemExit(main())
