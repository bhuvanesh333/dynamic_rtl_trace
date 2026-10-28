"""Independent raw Yosys schematic oracle; never calls production connectivity rules."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from rtl_netlist import NetlistJsonParser, TraceSelection
from run_graph_tests import approve_case

BASE = ROOT / 'testing_env'
LANES = {'$and': {'A','B','Y'}, '$or': {'A','B','Y'}, '$xor': {'A','B','Y'},
         '$xnor': {'A','B','Y'}, '$not': {'A','Y'}, '$buf': {'A','Y'},
         '$pos': {'A','Y'}, '$mux': {'A','B','Y'}}
REGISTERS = {'$ff','$dff','$dffe','$adff','$adffe','$sdff','$sdffe','$sdffce',
             '$dffsr','$dffsre','$aldff','$aldffe','$sr','$dlatch','$adlatch','$dlatchsr'}


class Schematic:
    def __init__(self, raw, top):
        self.modules = raw['modules']
        self.instances = {}
        self.signals = {}
        self.hidden = {}
        self.parents = {}
        self._expected_cache = {}
        def visit(path, kind):
            module = self.modules[kind]
            self.instances[path] = module
            for name in dict.fromkeys([*module.get('ports',{}), *module.get('netnames',{})]):
                data = module.get('netnames',{}).get(name, module.get('ports',{}).get(name))
                bits = data['bits']
                indices = list(range(data.get('offset',0), data.get('offset',0)+len(bits)))
                if data.get('upto'): indices.reverse()
                self.signals[path+'.'+name] = (path, dict(zip(indices,bits)))
                self.hidden[path+'.'+name] = bool(data.get('hide_name',0))
            for name, cell in module.get('cells',{}).items():
                if cell['type'] in self.modules:
                    child = path+'.'+name
                    self.parents[child] = (path,name,cell)
                    visit(child,cell['type'])
        visit(top, top)

    def expected(self, signal_id, selected, direction):
        key=(signal_id,None if selected is None else frozenset(selected),direction)
        if key not in self._expected_cache:
            self._expected_cache[key]=self._expected_uncached(signal_id,selected,direction)
        return self._expected_cache[key]

    def _expected_uncached(self, signal_id, selected, direction):
        instance, indices = self.signals[signal_id]
        source = {i:w for i,w in indices.items() if selected is None or i in selected}
        wires = {w for w in source.values() if isinstance(w,int)}
        entry, exit = ('input','output') if direction=='forward' else ('output','input')
        result = {}
        def emit(target, cell, kind, pairs):
            if selected is None:
                if target==signal_id: return
                result[(target,cell,kind)] = None
            elif pairs:
                result.setdefault((target,cell,kind),set()).update(pairs)
        def literal(value, context, cell, pairs):
            emit(context+':const:'+value,cell,'through_cell' if cell else 'constant',pairs)
        def named(scope, pairs, cell=None, kind='through_cell'):
            for target,(path,target_bits) in self.signals.items():
                if path!=scope: continue
                mapped = {(i,j) for i,w in pairs for j,t in target_bits.items()
                          if isinstance(t,int) and w==t and not (signal_id==target and i==j)}
                emit(target,cell,kind,mapped) if mapped else None
        for i,w in source.items():
            if isinstance(w,str): literal(w,f'{signal_id}:bit:{i}',None,{(i,0)})
        named(instance,{(i,w) for i,w in source.items() if isinstance(w,int)},kind='alias')
        module = self.instances[instance]
        if instance in self.parents:
            parent,name,cell = self.parents[instance]
            cid=parent+':cell:'+name
            pairs=set()
            for pin,port in module['ports'].items():
                if port['direction'] not in (exit,'inout'): continue
                for pos,(child_wire,parent_wire) in enumerate(zip(port['bits'],cell['connections'][pin])):
                    for i,w in source.items():
                        if isinstance(w,int) and child_wire==w:
                            if isinstance(parent_wire,int): pairs.add((i,parent_wire))
                            else: literal(parent_wire,f'{cid}:pin:{pin}:{pos}',cid,{(i,0)})
            named(parent,pairs,cid)
        for name,cell in module.get('cells',{}).items():
            cid=instance+':cell:'+name
            con=cell['connections']; directions=cell['port_directions']
            matched=[(pin,pos,i) for pin,values in con.items() if directions[pin] in (entry,'inout')
                     for pos,w in enumerate(values) if isinstance(w,int) and w in wires
                     for i,t in source.items() if w==t]
            if not matched: continue
            if cell['type'] in self.modules:
                child=instance+'.'+name
                child_module=self.modules[cell['type']]
                for pin,pos,i in matched:
                    w=child_module['ports'][pin]['bits'][pos]
                    if isinstance(w,str): literal(w,f'{cid}:pin:{pin}:{pos}',cid,{(i,0)})
                    else:
                        target=child+'.'+pin
                        pairs={(i,j) for j,t in self.signals[target][1].items() if t==w}
                        emit(target,cid,'through_cell',pairs)
                continue
            lanes={'D','Q'} if cell['type'] in REGISTERS else LANES.get(cell['type'],set())
            equal=len({len(con[p]) for p in lanes if p in con})==1 and bool(lanes)
            pairs=set()
            for pin,pos,i in matched:
                for target_pin,values in con.items():
                    if directions[target_pin] not in (exit,'inout'): continue
                    positions=[pos] if selected is not None and equal and pin in lanes and target_pin in lanes else range(len(values))
                    for j in positions:
                        w=values[j]
                        if isinstance(w,int): pairs.add((i,w))
                        else: literal(w,f'{cid}:pin:{target_pin}:{j}',cid,{(i,0)})
            named(instance,pairs,cid)
        return result

    def endpoints(self, signal_id, selected, direction):
        """Reference reachability, including terminal literals and cycle boundaries."""
        root=(signal_id,None if selected is None else frozenset(selected))
        pending=[(root,frozenset())]
        endpoints=set()
        while pending:
            current, ancestors=pending.pop()
            name,bits=current
            edges=self.expected(name,bits,direction)
            if not edges and ancestors: endpoints.add(current)
            for (target,_,_),pairs in edges.items():
                target_bits=None if bits is None else frozenset(b for _,b in pairs)
                endpoint=(target,target_bits)
                if not self.hidden.get(target,False) or endpoint in ancestors or endpoint==current:
                    endpoints.add(endpoint)
                else:
                    pending.append((endpoint,ancestors|{current}))
        return endpoints


def normalized(edges):
    return sorted([dict(target=t,cell=c,kind=k,bit_pairs=None if p is None else sorted(map(list,p)))
                   for (t,c,k),p in edges.items()],key=lambda e:(e['target'],e['cell'] or '',e['kind']))


def check_case(case_file):
    case=json.loads(case_file.read_text())
    args=case['arguments']; module=args['module']
    netlist=ROOT/args['rtl_workspace']; netlist=netlist.parent/'yosys_file/netlist.json'
    oracle=Schematic(json.loads(netlist.read_text()),module)
    expected_records=[]; failures=[]
    parser=NetlistJsonParser.from_file(netlist)
    for signal_id,(_,indices) in oracle.signals.items():
        bits=sorted(indices)
        selections=[None]
        if len(bits)<=8:
            selections += [set(group) for n in range(1,len(bits)+1) for group in itertools.combinations(bits,n)]
        else:
            selections += [set(bits[a:b+1]) for a in range(len(bits)) for b in range(a,len(bits))]
        for direction in ('forward','backward'):
            # Reusing the graph additionally exercises incremental caches and mode transitions.
            graph=parser.start_trace(TraceSelection(signal_id),direction)
            for selected in selections:
                selection=TraceSelection(signal_id) if selected is None else TraceSelection(signal_id,mode='bit',bits=selected)
                parser.trace_engine.expand(graph,selection,direction)
                parser.trace_engine._drain_queue(graph)
                reference=oracle.expected(signal_id,selected,direction)
                actual={(e.target,e.through_cell,e.kind):None if selected is None else set(e.bit_pairs)
                        for e in graph.connections(selection,direction)}
                record=dict(signal=signal_id,direction=direction,bits=None if selected is None else sorted(selected),expected=normalized(reference))
                expected_records.append(record)
                if actual!=reference:
                    failures.append(dict(**record,actual=normalized(actual)))
                expected_endpoints=oracle.endpoints(signal_id,selected,direction)
                routes=parser.trace(graph,selection,direction)
                actual_endpoints={(end.signal_id,None if end.mode=='signal' else end.bits) for _,end in routes}
                def endpoint_data(values):
                    return sorted([dict(signal=name,bits=None if bits is None else sorted(bits)) for name,bits in values],key=lambda x:(x['signal'],str(x['bits'])))
                record['expected_endpoints']=endpoint_data(expected_endpoints)
                if expected_endpoints!=actual_endpoints:
                    failures.append(dict(**record,actual_endpoints=endpoint_data(actual_endpoints)))
    folder=BASE/'results'/case['test_id']
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'schematic_expected.json').write_text(json.dumps(expected_records,indent=2)+'\n')
    (folder/'schematic_mismatches.json').write_text(json.dumps(failures,indent=2)+'\n')
    # A captured graph is eligible for approval only after its edges are independently audited.
    candidate_path=folder/'candidate_expected.json'
    audited=False
    if candidate_path.exists() and not failures:
        candidate=json.loads(candidate_path.read_text())
        assert candidate['case_sha256']==hashlib.sha256(case_file.read_bytes()).hexdigest(), 'Stale candidate'
        for item in candidate['graphs']:
            current=item['graph']['current']
            selected=None if current['mode']=='signal' else set(current['bits'])
            # These Level 1 conversations stay at the output root. Rebuild the
            # complete accumulated topology independently, including hidden nodes.
            pending=[current['signal']]; visited=set(); expected_edges=set(); expected_nodes={current['signal']}
            while pending:
                source=pending.pop()
                if source in visited: continue
                visited.add(source)
                for target,cell,kind in oracle.expected(source,None,current['direction']):
                    expected_edges.add((source,target,cell,kind,current['direction']))
                    expected_nodes.add(target)
                    if oracle.hidden.get(target,False): pending.append(target)
            actual_edges={(e['source'],e['target'],e['cell'],e['kind'],e['direction']) for e in item['graph']['edges']}
            assert actual_edges==expected_edges, 'Incomplete or extra candidate topology'
            assert {n['id'] for n in item['graph']['nodes']}==expected_nodes, 'Incorrect candidate node set'
            expected_endpoints=oracle.endpoints(current['signal'],selected,current['direction'])
            actual_endpoints={(p['endpoint'],None if selected is None else frozenset(p['endpoint_bits'])) for p in item['graph']['paths']}
            assert actual_endpoints==expected_endpoints, 'Candidate endpoints differ from independent schematic'
            for path in item['graph']['paths']:
                source=current['signal']; bits=selected
                for edge in path['edges']:
                    assert edge['source']==source and edge['direction']==current['direction'], 'Discontinuous candidate path'
                    key=(edge['target'],edge['cell'],edge['kind'])
                    allowed=oracle.expected(source,bits,current['direction'])
                    assert key in allowed, ('Unexpected candidate path edge',edge)
                    if bits is not None:
                        assert set(map(tuple,edge['bit_pairs']))==allowed[key], 'Incorrect candidate path bit pairs'
                        bits={b for _,b in allowed[key]}
                    source=edge['target']
                assert source==path['endpoint'], 'Candidate path endpoint mismatch'
            for edge in item['graph']['edges']:
                source=edge['source']
                if source not in oracle.signals: continue
                key=(edge['target'],edge['cell'],edge['kind'])
                assert key in oracle.expected(source,None,edge['direction']), ('Candidate edge',edge)
                pairs=oracle.expected(source,set(oracle.signals[source][1]),edge['direction']).get(key,set())
                assert set(map(tuple,edge['cached_bit_pairs'])) <= (pairs or set()), ('Candidate mapping',edge)
        candidate['independent_verification']=dict(oracle='raw Yosys schematic pin connectivity',
                scenarios=len(expected_records),signals=len(oracle.signals),netlist_sha256=hashlib.sha256(netlist.read_bytes()).hexdigest(),
                expected_file='schematic_expected.json',policy='exact supported lanes; conservative unsupported cells')
        candidate_path.write_text(json.dumps(candidate,indent=2)+'\n')
        approve_case(case_file)
        audited=True
    parser.close()
    result=dict(test_id=case['test_id'],signals=len(oracle.signals),scenarios=len(expected_records),
                mismatches=len(failures),candidate_verified=audited,status='FAIL' if failures else 'PASS')
    summary_file=BASE/'results/level1_schematic_summary.json'
    previous=json.loads(summary_file.read_text()) if summary_file.exists() else []
    previous=[item for item in previous if item['test_id']!=case['test_id']]+[result]
    summary_file.write_text(json.dumps(sorted(previous,key=lambda x:x['test_id']),indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-id')
    args=parser.parse_args()
    results=[]
    for case in sorted((BASE/'cases').glob('TC1*/*.json')):
        if case.stem!=case.parent.name or not case.stem[2:].isdigit() or (args.test_id and case.stem!=args.test_id): continue
        try: result=check_case(case)
        except Exception as exc: result=dict(test_id=case.stem,status='ERROR',error=str(exc))
        results.append(result)
        print(json.dumps(result),flush=True)
    summary_file=BASE/'results/level1_schematic_summary.json'
    if args.test_id and summary_file.exists():
        updates={r['test_id']:r for r in results}
        previous=json.loads(summary_file.read_text())
        stored=[updates.pop(r['test_id'],r) for r in previous]+list(updates.values())
    else: stored=results
    summary_file.write_text(json.dumps(stored,indent=2)+'\n')
    return int(not results or any(r['status']!='PASS' for r in results))


if __name__=='__main__': raise SystemExit(main())

