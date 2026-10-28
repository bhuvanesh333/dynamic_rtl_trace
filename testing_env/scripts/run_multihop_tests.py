"""Execute prescribed multi-hop CLI journeys and independently audit every graph."""
import argparse
from html import escape
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from rtl_netlist import NetlistJsonParser, TraceSelection
from run_graph_tests import run_case, approve_case
from verify_level1_schematic import Schematic
from generate_test_plan import main as generate_reports
BASE=ROOT/'testing_env'


def audit(candidate, states, oracle, direction):
    """Accumulate independent schematic expansions across the complete journey."""
    nodes=set(); edges=set(); mappings={}
    assert len(candidate['graphs'])==len(states)
    for item,(signal,selected) in zip(candidate['graphs'],states):
        graph=item['graph']
        assert graph['current']==dict(signal=signal,mode='signal' if selected is None else 'bit',
                                      bits=[] if selected is None else sorted(selected),direction=direction)
        pending=[(signal,None if selected is None else frozenset(selected))]; visited=set()
        nodes.add(signal)
        while pending:
            source,bits=pending.pop()
            if (source,bits) in visited:continue
            visited.add((source,bits))
            for (target,cell,kind),pairs in oracle.expected(source,bits,direction).items():
                key=(source,target,cell,kind,direction)
                edges.add(key);nodes.add(target)
                if pairs is not None:mappings.setdefault(key,set()).update(pairs)
                if oracle.hidden.get(target,False):
                    pending.append((target,None if bits is None else frozenset(b for _,b in pairs)))
        actual_edges={(e['source'],e['target'],e['cell'],e['kind'],e['direction']) for e in graph['edges']}
        assert actual_edges==edges, ('Accumulated topology differs',signal)
        assert {n['id'] for n in graph['nodes']}==nodes, ('Accumulated nodes differ',signal)
        for e in graph['edges']:
            key=(e['source'],e['target'],e['cell'],e['kind'],e['direction'])
            assert set(map(tuple,e['cached_bit_pairs']))==mappings.get(key,set()), ('Cached mappings differ',e)
        actual_endpoints={(p['endpoint'],None if selected is None else frozenset(p['endpoint_bits'])) for p in graph['paths']}
        assert actual_endpoints==oracle.endpoints(signal,selected,direction), ('Incomplete endpoints',signal)
        for path in graph['paths']:
            current=signal;bits=selected
            for e in path['edges']:
                assert e['source']==current and e['direction']==direction
                expected=oracle.expected(current,bits,direction)
                key=(e['target'],e['cell'],e['kind'])
                assert key in expected
                if bits is not None:
                    assert set(map(tuple,e['bit_pairs']))==expected[key]
                    bits={b for _,b in expected[key]}
                current=e['target']
            assert current==path['endpoint']


def build_and_run(number,direction,bits):
    test_id=f'TC{number}'
    module='multihop_chain'
    rtl=ROOT/'Design/test_designs/level1/multihop/chain/rtl'
    rtl.mkdir(parents=True,exist_ok=True)
    (rtl/'multihop_chain.sv').write_text('''module multihop_chain (
    input wire [3:0] a, b,
    output wire [3:0] y
);
wire [3:0] stage1, stage2;
assign stage1 = a & b;
assign stage2 = stage1 | b;
assign y = ~stage2;
endmodule
''')
    # First generate a netlist via the existing CLI; this also validates initial RTL loading.
    folder=BASE/'cases'/test_id;folder.mkdir(parents=True,exist_ok=True)
    file=folder/(test_id+'.json')
    if file.exists() and not json.loads(file.read_text()).get('title','').startswith('Multi-hop:'):
        raise ValueError('Refusing to replace unrelated '+test_id)
    route=['a','stage1','stage2','y'] if direction=='forward' else ['y','stage2','stage1','a']
    case=dict(test_id=test_id,title=f'Multi-hop: {direction}, '+('signal' if bits is None else 'bits '+str(sorted(bits))),
        arguments=dict(yosys=True,rtl_workspace=rtl.relative_to(ROOT).as_posix(),module=module,
                       signal_name=route[0],bit_range='None',direction=direction),
        timeout_seconds=120,steps=[dict(input='q',checkpoint='CP00',description='Load initial root.')])
    file.write_text(json.dumps(case,indent=2)+'\n')
    result=run_case(file,record=True)
    assert result['passed'],result.get('error')
    netlist=rtl.parent/'yosys_file/netlist.json'
    oracle=Schematic(json.loads(netlist.read_text()),module)
    states=[];steps=[]
    with NetlistJsonParser.from_file(netlist) as parser:
        root=TraceSelection(module+'.'+route[0]);graph=parser.start_trace(root,direction)
        current=root
        def step(command,description):
            states.append((current.signal_id,None if current.mode=='signal' else set(current.bits)))
            steps.append(dict(input=command,checkpoint=f'CP{len(steps):02d}',description=description))
        if bits is not None:
            command='bits all' if bits==set(range(4)) else 'bits '+(str(next(iter(bits))) if len(bits)==1 else f'{max(bits)}:{min(bits)}')
            step(command,'Initial signal state; select requested bits.')
            current=TraceSelection(root.signal_id,mode='bit',bits=bits)
        selections=[current]
        for name in route[1:]:
            paths=parser.trace(graph,current,direction)
            matches=[(i,end) for i,(_,end) in enumerate(paths,1) if end.signal_id==module+'.'+name]
            assert matches, ('Prescribed hop is missing',current,name)
            connection_number,end=matches[0]
            step(str(connection_number),f'Trace {current.signal_id} to {end.signal_id}; verify all branches before selecting this hop.')
            current=end;selections.append(current)
        assert not parser.trace(graph,current,direction), 'Expected terminal input/output'
        step('b','Verify terminal branch; navigate back one hop.')
        current=selections[-2]
        step('r','Verify previous hop and preserved bit selection; return to root.')
        current=root
        step('bits all','Verify original signal-mode root and accumulated graph; select all bits.')
        current=TraceSelection(root.signal_id,mode='bit',bits=set(range(4)))
        step('signal','Verify all-bit refinement after multi-hop navigation.')
        current=root
        step('q','Verify switch back to signal mode; quit.')
    case['steps']=steps
    file.write_text(json.dumps(case,indent=2)+'\n')
    result=run_case(file,record=True)
    assert result['passed'],result.get('error')
    candidate_file=BASE/'results'/test_id/'candidate_expected.json'
    candidate=json.loads(candidate_file.read_text())
    audit(candidate,states,oracle,direction)
    candidate['independent_verification']=dict(oracle='raw schematic accumulated graph audit',
        checkpoints=len(states),hops=3,direction=direction,route=route,
        netlist_sha256=hashlib.sha256(netlist.read_bytes()).hexdigest())
    candidate_file.write_text(json.dumps(candidate,indent=2)+'\n')
    approve_case(file)
    result=run_case(file)
    assert result['passed'],result.get('error')
    return dict(test_id=test_id,status='PASS',direction=direction,bits=None if bits is None else sorted(bits),
                route=route,hops=3,checkpoints=len(states))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-id')
    args=parser.parse_args()
    if args.test_id and args.test_id not in {f'TC{n}' for n in range(201,207)}:
        parser.error('Choose TC201 through TC206')
    scenarios=[('forward',None),('backward',None),('forward',{2}),('backward',{1}),
               ('forward',{1,2,3}),('backward',set(range(4)))]
    results=[]
    for number,(direction,bits) in enumerate(scenarios,201):
        if args.test_id and args.test_id!=f'TC{number}':continue
        try:result=build_and_run(number,direction,bits)
        except Exception as exc:result=dict(test_id=f'TC{number}',status='FAIL',error=str(exc))
        results.append(result);print(json.dumps(result),flush=True)
    output=BASE/'results/multihop_summary.json'
    if args.test_id and output.exists():
        updates={r['test_id']:r for r in results}
        results=[updates.pop(r['test_id'],r) for r in json.loads(output.read_text())]+list(updates.values())
    output.write_text(json.dumps(results,indent=2)+'\n')
    rows=[]
    for result in results:
        values=[f'<a href="{result["test_id"]}/TEST_PLAN.html">{result["test_id"]}</a>',
                escape(result.get('direction','')),escape(str(result.get('bits','signal'))),
                escape(' → '.join(result.get('route',[]))),str(result.get('checkpoints',0)),
                escape(result['status']),escape(result.get('error',''))]
        rows.append('<tr>'+''.join('<td>'+v+'</td>' for v in values)+'</tr>')
    plan='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Multi-hop trace tests</title>
<style>body{font:16px/1.6 system-ui;margin:32px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccd4df;padding:10px;text-align:left}th{background:#193b65;color:white}</style>
<h1>Multi-hop interactive trace tests</h1>
<p>RTL: stage1 = a &amp; b; stage2 = stage1 | b; y = ~stage2. Each route follows three visible hops through actual CLI connection selections.</p>
<p>Each case checks initial state, each signal hop, terminal branch, back with preserved bit selection, root restoration, all-bit refinement and return to signal mode. Backward traces retain the alternative b branches.</p>
<p>The independent raw-schematic oracle audits all accumulated nodes, edges and cached bit mappings at every checkpoint, complete endpoint sets, and every path edge. Baselines are approved only after this audit. These bitwise operators use exact lane mappings.</p>
<table><tr><th>Test</th><th>Direction</th><th>Bits (None = signal)</th><th>Route</th><th>Checkpoints</th><th>Status</th><th>Error</th></tr>'''
    (BASE/'reports/MULTIHOP_TEST_PLAN.html').write_text(plan+''.join(rows)+'</table></html>',encoding='utf-8')
    generate_reports(['--all'])
    return int(not results or any(r['status']!='PASS' for r in results))


if __name__=='__main__':raise SystemExit(main())
