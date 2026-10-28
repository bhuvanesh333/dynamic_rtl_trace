"""Interactive forward/backward navigation for each existing TC101--TC151 RTL."""
import argparse
from collections import deque
from contextlib import redirect_stdout
import io
from html import escape
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from rtl_netlist import NetlistJsonParser, TraceSelection
from run_graph_tests import run_case, approve_case
from run_multihop_tests import audit
from verify_level1_schematic import Schematic
from generate_test_plan import main as generate_reports
BASE=ROOT/'testing_env'


def save_results(results):
    path=BASE/'results/level1_navigation_summary.json'
    previous=json.loads(path.read_text()) if path.exists() else []
    updates={r['test_id']:r for r in results}
    merged=[updates.pop(r['test_id'],r) for r in previous]+list(updates.values())
    path.write_text(json.dumps(merged,indent=2)+'\n')
    return merged


def render_report(results):
    rows=[]
    for result in sorted(results,key=lambda r:r['test_id']):
        journeys=result.get('journeys',[])
        route_text='; '.join(j['mode']+': '+' → '.join(s.split('.',1)[-1] for s in j['route']) for j in journeys)
        values=[escape(result['base_test']),
                '<a href="'+escape(result['test_id'],quote=True)+'/TEST_PLAN.html">'+escape(result['test_id'])+'</a>',
                escape(result['direction']),escape(route_text),str(result.get('checkpoints',0)),
                escape(result['status']),escape(result.get('error',''))]
        rows.append('<tr>'+''.join('<td>'+v+'</td>' for v in values)+'</tr>')
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Level 1 navigation coverage</title>
<style>body{font:16px/1.6 system-ui;margin:32px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccd4df;padding:10px;text-align:left;white-space:pre-wrap}th{background:#193b65;color:white}</style>
<h1>TC101–TC151 interactive navigation coverage</h1>
<p>Two companion tests per original RTL: forward and backward. Each executes signal, single-bit, range and all-bit journeys through actual visible RTL signals, followed by back/root navigation, repeated bit refinement and signal-mode restoration.</p>
<p>Single-operator designs have one hop; pipelines, fanout and hierarchy designs have more. The original RTL is preserved. Feedback boundaries are distinguished from terminal branches. Every checkpoint's accumulated graph and routes are independently audited against the schematic.</p>
<table><tr><th>Base</th><th>Navigation test</th><th>Direction</th><th>Routes by mode</th><th>Checkpoints</th><th>Status</th><th>Error</th></tr>'''
    (BASE/'reports/LEVEL1_NAVIGATION.html').write_text(page+''.join(rows)+'</table></html>',encoding='utf-8')


def route_to(parser,graph,root,target,direction):
    queue=deque([(root,[])])
    visited=set()
    while queue:
        current,route=queue.popleft()
        if current.signal_id==target:return route
        if current in visited:continue
        visited.add(current)
        for number,(_,endpoint) in enumerate(parser.trace(graph,current,direction),1):
            if graph.signal(endpoint.signal_id).constant_value is None:
                queue.append((endpoint,route+[(number,endpoint)]))
    return None


def run_navigation(base_id,direction):
    original=json.loads((BASE/'cases'/base_id/(base_id+'.json')).read_text())
    arguments=dict(original['arguments']);module=arguments['module']
    rtl=ROOT/arguments['rtl_workspace'];netlist=rtl.parent/'yosys_file/netlist.json'
    raw=json.loads(netlist.read_text())
    ports=raw['modules'][module]['ports']
    inputs=[n for n,p in ports.items() if p['direction']=='input']
    primary=next((n for n in ('a','d','en','clk') if n in inputs),inputs[0])
    output=next(n for n,p in ports.items() if p['direction']=='output')
    root_name=primary if direction=='forward' else output
    target=module+'.'+(output if direction=='forward' else primary)
    arguments.update(direction=direction,signal_name=root_name,yosys=False)
    oracle=Schematic(raw,module)
    steps=[];states=[];journeys=[]
    with NetlistJsonParser.from_file(netlist) as parser:
        root=TraceSelection(module+'.'+root_name);graph=parser.start_trace(root,direction);current=root
        def step(command,description):
            states.append((current.signal_id,None if current.mode=='signal' else set(current.bits)))
            steps.append(dict(input=command,checkpoint=f'CP{len(steps):02d}',description=description))
        bits=sorted(graph.signal(root.signal_id).bit_indices)
        single=next((bit for bit in bits if route_to(parser,graph,TraceSelection(root.signal_id,mode='bit',bits={bit}),target,direction) is not None),None)
        assert single is not None, 'No data bit reaches the target'
        selected_range=set(b for b in bits if min(single,bits[0])<=b<=max(single,bits[min(1,len(bits)-1)]))
        for mode,selected in [('signal',None),('single',{single}),('range',selected_range),('all',set(bits))]:
            if selected is not None:
                command='bits all' if mode=='all' else 'bits '+(str(single) if mode=='single' else f'{max(selected)}:{min(selected)}')
                step(command,f'{mode}: select bits at the original root.')
                current=TraceSelection(root.signal_id,mode='bit',bits=selected)
            route=route_to(parser,graph,current,target,direction)
            assert route, ('No route',mode,root.signal_id,target)
            history=[current];names=[current.signal_id]
            for _,planned in route:
                paths=parser.trace(graph,current,direction)
                # Resolve the chosen endpoint in the current CLI ordering.
                number,end=next((n,e) for n,(_,e) in enumerate(paths,1) if e==planned)
                step(str(number),f'{mode}: follow {current.signal_id} to {end.signal_id}; check all available branches.')
                current=end;history.append(current);names.append(current.signal_id)
            terminal=not parser.trace(graph,current,direction)
            step('b',f'{mode}: verify '+('terminal branch' if terminal else 'output boundary with feedback/aliases')+'; go back one hop.')
            current=history[-2]
            step('r',f'{mode}: verify previous hop and selected bits; return to original root.')
            current=root
            journeys.append(dict(mode=mode,route=names,hops=len(route),terminal=terminal,bits=None if selected is None else sorted(selected)))
        step('bits all','Verify root reset to signal mode; refine all root bits again.')
        current=TraceSelection(root.signal_id,mode='bit',bits=set(bits))
        step('signal','Verify repeated all-bit refinement and cached mappings; switch to signal mode.')
        current=root
        step('q','Verify final signal mode and accumulated graph; quit cleanly.')
    test_id=base_id+('_NAV_FWD' if direction=='forward' else '_NAV_BWD')
    folder=BASE/'cases'/test_id;folder.mkdir(parents=True,exist_ok=True)
    file=folder/(test_id+'.json')
    case=dict(test_id=test_id,title=f'{base_id}: {direction} signal/single/range/all navigation',
              arguments=arguments,timeout_seconds=120,steps=steps,
              description='Follows actual visible RTL signals; single-operator RTLs have fewer hops than pipelines or hierarchical RTLs.')
    file.write_text(json.dumps(case,indent=2)+'\n',encoding='utf-8')
    recorded=run_case(file,record=True)
    assert recorded['passed'],recorded.get('error')
    candidate_file=BASE/'results'/test_id/'candidate_expected.json'
    candidate=json.loads(candidate_file.read_text())
    audit(candidate,states,oracle,direction)
    candidate['independent_verification']=dict(oracle='accumulated raw schematic',base_test=base_id,journeys=journeys,checkpoints=len(steps))
    candidate_file.write_text(json.dumps(candidate,indent=2)+'\n',encoding='utf-8')
    approve_case(file)
    result=run_case(file)
    assert result['passed'],result.get('error')
    return dict(test_id=test_id,base_test=base_id,direction=direction,status='PASS',checkpoints=len(steps),journeys=journeys)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-id',choices=[f'TC{n}' for n in range(101,152)])
    args=parser.parse_args()
    results=[]
    for n in range(101,152):
        base_id=f'TC{n}'
        if args.test_id and args.test_id!=base_id:continue
        for direction in ('forward','backward'):
            try:result=run_navigation(base_id,direction)
            except Exception as exc:result=dict(test_id=base_id+('_NAV_FWD' if direction=='forward' else '_NAV_BWD'),base_test=base_id,direction=direction,status='FAIL',error=str(exc))
            results.append(result);print(json.dumps(result),flush=True)
            save_results(results)
    render_report(json.loads((BASE/'results/level1_navigation_summary.json').read_text()))
    with redirect_stdout(io.StringIO()):generate_reports(['--all'])
    return int(any(r['status']!='PASS' for r in results))


if __name__=='__main__':raise SystemExit(main())
