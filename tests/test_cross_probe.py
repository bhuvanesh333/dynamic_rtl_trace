"""Focused cross-probing contracts and real compiler/CLI round trips."""
from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from dataclasses import replace
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from configuration import AppConfig, DesignConfig, RtlTraceConfig, SchematicConfig, default_yosys_executable
from cross_probe import CrossProbeResolver
from cross_probe.cli import choose_target
from cross_probe.resolver import source_spans
from main import TraceApplication, parse_arguments
from rtl_netlist import NetlistJsonParser, TraceSelection
from rtl_netlist.cli.navigator import navigate
from rtl_trace import AstIndex, RtlSignalQuery, RtlTraceAst
from rtl_trace.models import SourceLocation, SourceSelection
from rtl_trace.cli.source_selection import integer_constant
from generate_netlist import NetlistGenerator
from rtl_sources import RtlSources

ROOT = Path(__file__).resolve().parents[1]


def location(file, line, col, end=None):
    data = dict(source_file_start=str(file), source_line_start=line,
                source_column_start=col, source_line_end=line)
    if end is not None:
        data['source_column_end'] = end
    return data


def synthetic_design(base):
    """Shared Slang instance body, different instance identities and nonzero indices."""
    source = base / 'Probe File.sv'
    lines = ['module leaf(input wire [7:4] a, input wire [1:0] i, output wire [3:0] y, output wire bit_o);',
             'assign y = a[7:4];', 'assign bit_o = a[5];', 'assign bit_o = a[i];', 'endmodule',
             'module top; endmodule']
    source.write_text('\n'.join(lines)+'\n')
    apos = lines[0].index(' a,')+2
    ipos = lines[0].index(' i,')+2
    ypos = lines[0].index(' y,')+2
    bpos = lines[0].index(' bit_o')+2
    def named(name, addr, line, col):
        return dict(kind='NamedValue', symbol=f'{addr} {name}', type='logic',
                    **location(source, line, col, col+len(name)))
    def literal(value, line, col):
        return dict(kind='IntegerLiteral', constant=str(value), value=str(value),
                    **location(source, line, col, col+len(str(value))))
    declarations = [dict(kind='Variable', addr=addr, name=name, type=kind,
                         **location(source,1,col)) for addr,name,kind,col in
                    [(201,'a','logic[7:4]',apos),(202,'i','logic[1:0]',ipos),
                     (203,'y','logic[3:0]',ypos),(204,'bit_o','logic',bpos)]]
    ports = [dict(kind='Port',addr=210+n,name=name,internalSymbol=f'{201+n} {name}',
                  direction='In' if n<2 else 'Out') for n,name in enumerate(['a','i','y','bit_o'])]
    blocks=[]
    for line,target,refpos in [(2,'y',12),(3,'bit_o',16),(4,'bit_o',16)]:
        ref=named('a',201,line,refpos)
        if line==2:
            right=dict(kind='RangeSelect',selectionKind='Simple',value=ref,
                       left=literal(7,line,14),right=literal(4,line,16),
                       **location(source,line,12,18))
        else:
            selector=literal(5,line,18) if line==3 else named('i',202,line,18)
            right=dict(kind='ElementSelect',value=ref,selector=selector,
                       **location(source,line,16,20))
        assignment=dict(kind='Assignment',left=named(target,203 if line==2 else 204,line,8),
                        right=right,**location(source,line,8,len(lines[line-1])+1))
        blocks.append(dict(kind='ContinuousAssign',assignment=assignment))
    body=dict(kind='InstanceBody',addr=1000,definition='100 leaf',members=[*declarations,*ports,*blocks])
    top_body=dict(kind='InstanceBody',addr=2000,definition='200 top',members=[
        dict(kind='Instance',name='u_a',body=body),dict(kind='Instance',name='u_b',body='1000 leaf')])
    ast=base/'ast_source.json';ast.write_text(json.dumps(dict(design=dict(kind='Root',members=[dict(kind='Instance',name='top',body=top_body)]))))
    def net(bits, line, col, offset=0):
        return dict(bits=bits,offset=offset,attributes=dict(src=f'{source}:{line}.{col}'))
    child=dict(attributes=dict(hdlname='leaf'),ports={
        'a':dict(direction='input',bits=[2,3,4,5],offset=4),
        'i':dict(direction='input',bits=[6,7]),
        'y':dict(direction='output',bits=[2,3,4,5]),
        'bit_o':dict(direction='output',bits=[3])},
        netnames={'a':net([2,3,4,5],1,apos,4),'i':net([6,7],1,ipos),
                  'y':net([2,3,4,5],1,ypos),'bit_o':net([3],1,bpos)},
        cells={'buffer':dict(type='$buf',port_directions={'A':'input','Y':'output'},
                             connections={'A':[2,3,4,5],'Y':[2,3,4,5]},attributes={})})
    top=dict(attributes={'top':'1'},ports={'a':dict(direction='input',bits=[2,3,4,5],offset=4),
                                         'y':dict(direction='output',bits=[8,9,10,11]),
                                         'z':dict(direction='output',bits=[12,13,14,15])},
             netnames={},cells={name:dict(type='leaf',port_directions={'a':'input','i':'input','y':'output','bit_o':'output'},
              connections={'a':[2,3,4,5],'i':[6,7],'y':list(range(start,start+4)),'bit_o':[20+n]},
              attributes={'src':f'{source}:{7+n}.2'}) for n,(name,start) in enumerate([('u_a',8),('u_b',12)])})
    modules={'top':top,'leaf':child}
    return source,ast,modules,apos


class MappingTests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='cross_probe_unit_')
        self.addCleanup(self.temporary.cleanup)
        self.base=Path(self.temporary.name)
        self.source,self.ast_path,self.modules,self.apos=synthetic_design(self.base)
        self.ast=AstIndex.from_file(self.ast_path);self.addCleanup(self.ast.close)
        self.query=RtlSignalQuery(self.ast.build_semantic_index(),source_base_dir=self.base)
        self.parser=self.parser_for(self.modules)
        self.resolver=CrossProbeResolver(self.parser,self.query)

    def parser_for(self,modules):
        path=self.base/f'netlist_{len(list(self.base.glob("netlist_*.json")))}.json'
        path.write_text(json.dumps({'modules':modules}))
        parser=NetlistJsonParser.from_file(path);self.addCleanup(parser.close);parser.build_module_hierarchy()
        return parser

    def target(self,line=3,column=16,**kwargs):
        return self.resolver.from_source(str(self.source),line,column,**kwargs)

    def test_repeated_instances_stay_separate(self):
        targets=self.target().targets
        self.assertEqual([t.selection.signal_id for t in targets],['top.u_a.a','top.u_b.a'])
        self.assertEqual([t.selection.bits for t in targets],[frozenset([5])]*2)

    def test_explicit_instance_and_module_filter(self):
        targets=self.target(module='leaf',instance='top.u_b').targets
        self.assertEqual(len(targets),1);self.assertEqual(targets[0].selection.signal_id,'top.u_b.a')
        with self.assertRaisesRegex(ValueError,'No indexed RTL signal'):
            self.target(instance='top.missing')

    def test_constant_range_and_cursor_on_bound(self):
        target=self.target(2,14,instance='top.u_a').targets[0]
        self.assertEqual(target.selection.bits,frozenset(range(4,8)))
        self.assertEqual(self.target(2,12,instance='top.u_a').targets[0].selection,target.selection)

    def test_cursor_on_literal_index_resolves_bus(self):
        self.assertEqual(self.target(3,18,instance='top.u_b').targets[0].selection.bits,frozenset([5]))

    def test_dynamic_index_is_not_confused_with_bus(self):
        bus=self.target(4,16,instance='top.u_a').targets[0]
        self.assertEqual(bus.selection.mode,'signal');self.assertIn('Dynamic',bus.note)
        index=self.target(4,18,instance='top.u_a').targets[0]
        self.assertEqual(index.selection.signal_id,'top.u_a.i');self.assertIsNone(index.note)

    def test_explicit_range_overrides_dynamic_or_inferred_bit(self):
        target=self.target(4,16,instance='top.u_a',bits=(6,5)).targets[0]
        self.assertEqual(target.selection.bits,frozenset([5,6]));self.assertIsNone(target.note)
        with self.assertRaisesRegex(ValueError,'outside'):
            self.target(instance='top.u_a',bits=(3,0))

    def test_declaration_cursor_within_name_not_rest_of_line(self):
        declaration=self.resolver.from_source(str(self.source),1,self.apos,instance='top.u_a')
        self.assertEqual(declaration.targets[0].selection.mode,'signal')
        with self.assertRaisesRegex(ValueError,'No indexed'):
            self.resolver.from_source(str(self.source),1,len(self.source.read_text().splitlines()[0])+3)
        target=self.resolver.from_source(str(self.source),1,self.source.read_text().splitlines()[0].index('bit_o')+3,
                                         instance='top.u_a').targets[0]
        self.assertEqual(target.selection.signal_id,'top.u_a.bit_o')

    def test_invalid_source_coordinates_and_filename(self):
        for line,col in [(0,1),(1,0),(-1,4)]:
            with self.assertRaisesRegex(ValueError,'positive'):
                self.target(line,col)
        with self.assertRaisesRegex(ValueError,'No indexed'):
            self.resolver.from_source(str(self.base/'other'/'Probe File.sv'),3,16)

    def test_invalid_or_oversized_override_is_rejected_before_allocation(self):
        for bits in [(0,3),(3,0,8),(True,0),'3:0']:
            with self.assertRaisesRegex(ValueError,'integer pair'):
                self.target(bits=bits)
        with self.assertRaisesRegex(ValueError,'larger than'):
            self.target(bits=(1000000000,0))

    def test_missing_instance_never_maps_to_sibling(self):
        mods=deepcopy(self.modules);mods['top']['cells'].pop('u_b')
        resolver=CrossProbeResolver(self.parser_for(mods),self.query)
        with self.assertRaisesRegex(ValueError,'instance is absent'):
            resolver.from_source(str(self.source),3,16,instance='top.u_b')
        choices=resolver.from_source(str(self.source),3,16)
        self.assertEqual(len(choices.targets),1);self.assertIn('top.u_b',choices.issues[0])

    def fake_query(self,signal):
        class Query:
            source_base_dir=self.base
            def source_selections(self,*args,**kwargs):
                return iter([SourceSelection(signal,signal.ast_node_id,frozenset([5]))])
        return Query()

    def test_hdl_alias_preserves_positions_with_different_indices(self):
        signal=self.query.index.find_signal('top.u_a','a')
        signal=replace(signal,name='internal')
        mods=deepcopy(self.modules);mods['leaf']['netnames']['renamed']={
            'bits':[2,3,4,5],'offset':0,'attributes':{'hdlname':'internal'}}
        resolver=CrossProbeResolver(self.parser_for(mods),self.fake_query(signal))
        target=resolver.from_source(str(self.source),3,16).targets[0]
        self.assertEqual(target.selection.signal_id,'top.u_a.renamed')
        self.assertEqual(target.selection.bits,frozenset([1]));self.assertEqual(target.rtl_bits,frozenset([5]))

    def test_multiple_aliases_require_choice(self):
        signal=replace(self.query.index.find_signal('top.u_a','a'),name='internal')
        mods=deepcopy(self.modules)
        for name in ['alias1','alias2']:
            mods['leaf']['netnames'][name]={'bits':[2,3,4,5],'offset':4,'attributes':{'hdlname':'internal'}}
        choices=CrossProbeResolver(self.parser_for(mods),self.fake_query(signal)).from_source(str(self.source),3,16)
        self.assertEqual(len(choices.targets),2)
        with patch('builtins.input',return_value='2'),redirect_stdout(io.StringIO()):
            selection=choose_target(choices)
        self.assertEqual(selection.signal_id,'top.u_a.alias2')
        with patch('builtins.input',side_effect=EOFError),redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError,'Ambiguous'):choose_target(choices)

    def test_truncated_alias_is_rejected_and_reported_among_other_candidates(self):
        signal=replace(self.query.index.find_signal('top.u_a','a'),name='internal')
        mods=deepcopy(self.modules)
        mods['leaf']['netnames']['partial']={'bits':[2,3],'attributes':{'hdlname':'internal'}}
        resolver=CrossProbeResolver(self.parser_for(mods),self.fake_query(signal))
        with self.assertRaisesRegex(ValueError,'widths differ'):
            resolver.from_source(str(self.source),3,16)
        mods['leaf']['netnames']['full']={'bits':[2,3,4,5],'offset':4,'attributes':{'hdlname':'internal'}}
        choices=CrossProbeResolver(self.parser_for(mods),self.fake_query(signal)).from_source(str(self.source),3,16)
        self.assertEqual(len(choices.targets),1);self.assertIn('partial',choices.issues[0])

    def test_multidimensional_flat_bit_mapping_is_not_guessed(self):
        for kind in ['logic[1:0][3:0]','logic$[0:3]']:
            signal=replace(self.query.index.find_signal('top.u_a','a'),type=kind)
            with self.assertRaisesRegex(ValueError,'single packed'):
                CrossProbeResolver(self.parser,self.fake_query(signal)).from_source(str(self.source),3,16)

    def test_optional_reverse_query_honors_regeneration_once(self):
        config=AppConfig(DesignConfig(workspace=self.base,output_dir=self.base,top='top'),
                         rtl_trace=RtlTraceConfig(enabled=False,rerun=True),
                         schematic=SchematicConfig(select={'module':'top','signal':'a'}))
        with ExitStack() as stack,patch('main.RtlTraceAst.generate',return_value=self.ast_path) as generate:
            load=TraceApplication(config)._query_loader(stack,None)
            first=load(required=False)
            self.assertIs(load(required=True),first)
            generate.assert_called_once()

    def test_source_fallback_and_optimized_away_diagnostic(self):
        signal=replace(self.query.index.find_signal('top.u_a','a'),name='internal')
        target=CrossProbeResolver(self.parser,self.fake_query(signal)).from_source(str(self.source),3,16).targets[0]
        self.assertEqual(target.mapping,'source_alias');self.assertEqual(target.selection.signal_id,'top.u_a.a')
        signal=replace(signal,source=SourceLocation('missing.sv',99,4))
        with self.assertRaisesRegex(ValueError,'possibly optimized away'):
            CrossProbeResolver(self.parser,self.fake_query(signal)).from_source(str(self.source),3,16)

    def test_reverse_declaration_assignments_and_bits(self):
        selected=TraceSelection('top.u_b.y','bit',frozenset([1]))
        result=self.resolver.signal_sources(selected)
        self.assertEqual(result.rtl_bits,(1,))
        self.assertEqual({r.instance for r in result.references},{'top.u_b'})
        self.assertTrue(any(r.kind=='declaration' and r.location.line==1 for r in result.references))
        self.assertTrue(any(r.kind.startswith('assignment') and r.location.line==2 for r in result.references))

    def test_reverse_without_ast_and_without_source(self):
        resolver=CrossProbeResolver(self.parser)
        source=resolver.signal_sources(TraceSelection('top.u_a.a'))
        self.assertTrue(source.references);self.assertIn('AST unavailable',source.notes[0])
        unavailable=resolver.signal_sources(TraceSelection('top.u_a:const:0'))
        self.assertFalse(unavailable.references);self.assertIn('No RTL source',unavailable.notes[-1])

    def test_cell_source_and_assignment_context_when_src_absent(self):
        source=self.resolver.cell_sources('top:cell:u_b')
        self.assertEqual(source.references[0].location.line,8)
        context=self.resolver.cell_sources('top.u_a:cell:buffer')
        self.assertTrue(any(r.location.line==2 for r in context.references))
        self.assertIn('not a unique',context.notes[-1])
        with self.assertRaisesRegex(ValueError,'Cell not found'):
            self.resolver.cell_sources('top:cell:not_real')

    def test_rtl_inspection_does_not_change_trace_and_bad_jump_recovers(self):
        selection=TraceSelection('top.u_a.a','bit',frozenset([5]))
        graph=self.parser.start_trace(selection,'forward');states=[]
        def capture(graph,current,paths):states.append((current,graph.direction))
        with patch('builtins.input',side_effect=['rtl','trace-rtl missing.sv 10 1','q']), \
             patch('rtl_netlist.cli.navigator.print_paths',side_effect=capture),redirect_stdout(io.StringIO()) as output:
            navigate(self.parser,graph,'forward',source_resolver=self.resolver)
        self.assertEqual(states,[(selection,'forward')]*3)
        self.assertIn('Cannot navigate RTL source:',output.getvalue())
        self.assertIn('declaration:',output.getvalue())

    def test_round_trip_to_new_root_preserves_case_and_spaces(self):
        initial=TraceSelection('top.u_a.y');graph=self.parser.start_trace(initial,'backward');states=[]
        command=f'trace-rtl {json.dumps(str(self.source))} 3 18 top.u_b'
        with patch('builtins.input',side_effect=[command,'r','q']), \
             patch('rtl_netlist.cli.navigator.print_paths',side_effect=lambda g,c,p:states.append((c,g.direction))),redirect_stdout(io.StringIO()):
            navigate(self.parser,graph,'backward',source_resolver=self.resolver)
        self.assertEqual(states[-1],(TraceSelection('top.u_b.a','bit',frozenset([5])),'backward'))

    def test_generated_cell_and_wire_are_operation_provenance(self):
        # Use a real gate-view insertion/rebuild with a deterministic synthesized
        # fixture; the cell/port interface is checked by the production code.
        mods=deepcopy(self.modules)
        mods['leaf']['cells']['buffer']['attributes']={'src':f'{self.source}:2.8-2.18'}
        parser=self.parser_for(mods);resolver=CrossProbeResolver(parser,self.query)
        graph=parser.start_trace(TraceSelection('top.u_a.a'),'forward')
        parser.trace(graph,graph.root_selection,'forward');parser.traversed_cells(graph)
        gates={'ports':{'A':{'direction':'input','bits':[2,3,4,5]},'Y':{'direction':'output','bits':[6,7,8,9]}},
               'cells':{f'buf{i}':{'type':'$_BUF_','port_directions':{'A':'input','Y':'output'},
                                 'connections':{'A':[2+i],'Y':[6+i]}} for i in range(4)}}
        with patch('rtl_netlist.tracing.gate_view.synthesize_cell',return_value=gates):
            parser.expand_cell(graph,'top.u_a:cell:buffer')
        index=graph.trace_engine.index;module=index.modules[index.model.instances['top.u_a'].module_type]
        wire=next(n for n in module['netnames'] if n.startswith('@gate/'))
        source=resolver.signal_sources(TraceSelection('top.u_a.'+wire),graph)
        self.assertIn('not an exact RTL signal',source.notes[0]);self.assertEqual(source.references[0].location.line,2)
        cell=next(n for n in module['cells'] if n.startswith('@gate/'))
        source=resolver.cell_sources('top.u_a:cell:'+cell,graph)
        self.assertIn('not an exact RTL gate',source.notes[0]);self.assertEqual(source.references[0].location.line,2)
        parser.collapse_cell(graph)
        self.assertFalse(resolver.signal_sources(TraceSelection('top.u_a.'+wire),graph).references)


class MetadataAndConfigTests(unittest.TestCase):
    def test_signed_constant_indices_and_unknowns(self):
        self.assertEqual(integer_constant({'constant': "32'shffffffff"}),-1)
        self.assertEqual(integer_constant({'constant':'-2'}),-2)
        self.assertIsNone(integer_constant({'constant':"4'bx001"}))

    def test_source_ranges_windows_and_multiple_origins(self):
        locations=list(source_spans(r'C:\rtl\Block.sv:12.3-14.9|/rtl/other.sv:5.2|not-a-source','/tmp'))
        self.assertEqual(len(locations),2)
        self.assertEqual(locations[0],SourceLocation('C:/rtl/Block.sv',12,3,14,9))
        self.assertFalse(list(source_spans('bad:0.1','/tmp')))

    def test_source_launch_needs_location_but_not_manual_selector(self):
        config=AppConfig(DesignConfig(workspace=ROOT/'Design/test_designs/sequential/DFF/rtl'),
                         rtl_trace=RtlTraceConfig(enabled=False,select={'file':'test.sv','line':1,'column':1}),
                         schematic=SchematicConfig(from_rtl=True))
        config.validate();self.assertEqual(config.schematic.select,{})
        config.rtl_trace.select.pop('column')
        with self.assertRaisesRegex(ValueError,'column is required'):config.validate()

    def test_legacy_name_selection_unchanged(self):
        config=parse_arguments(['--no-ast','--rtl-workspace',str(ROOT/'Design/test_designs/sequential/DFF/rtl'),
                                '--module','top_module_dff','--signal-name','a'])
        self.assertFalse(config.schematic.from_rtl);self.assertEqual(config.schematic.select['signal'],'a')

    def test_cli_filters_and_cross_probe_enable(self):
        config=parse_arguments(['--no-ast','--schematic-from-rtl','--rtl-workspace',str(ROOT/'Design/test_designs/sequential/DFF/rtl'),
                                '--source-file','x.sv','--source-line','1','--source-column','2',
                                '--source-instance','top.u_b','--source-scope','top.u_b.g[0]'])
        self.assertTrue(config.schematic.enabled);self.assertTrue(config.schematic.from_rtl)
        self.assertEqual(config.rtl_trace.select['instance'],'top.u_b')
        self.assertEqual(config.rtl_trace.select['scope'],'top.u_b.g[0]')


class CompilerCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        yosys=Path(default_yosys_executable())
        if not yosys.is_file() or not yosys.with_name('slang.exe' if sys.platform=='win32' else 'slang').is_file():
            raise unittest.SkipTest('Real Slang/Yosys integration requires the configured OSS CAD tools')
        cls.temporary=tempfile.TemporaryDirectory(prefix='cross probe integration ')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.base=Path(cls.temporary.name);cls.workspace=cls.base/'rtl';cls.workspace.mkdir()
        cls.source=cls.workspace/'Probe File.sv'
        cls.source.write_text('module leaf(input wire [7:4] a, input wire [1:0] i, output wire [3:0] y, output wire bit_o);\n'
                              'assign y = a[7:4];\nassign bit_o = a[i+4];\nendmodule\n'
                              'module top(input wire [7:4] a, input wire [1:0] i, output wire [3:0] y,z, output wire p,q);\n'
                              'leaf u_a(.a(a),.i(i),.y(y),.bit_o(p));\nleaf u_b(.a(a),.i(i),.y(z),.bit_o(q));\nendmodule\n')
        with redirect_stdout(io.StringIO()):
            RtlTraceAst(cls.workspace,cls.base,top='top',yosys_executable=yosys).generate()
            NetlistGenerator(cls.base,yosys,top='top').generate(RtlSources(cls.workspace,cls.base).prepare())

    def run_cli(self,*flags,commands='q\n'):
        command=[sys.executable,str(ROOT/'main.py'),'--no-ast','--rtl-workspace',str(self.workspace),
                 '--output-dir',str(self.base),'--top','top',*flags]
        return subprocess.run(command,input=commands,text=True,capture_output=True,cwd=ROOT,timeout=40)

    def source_flags(self):
        return ['--schematic-from-rtl','--source-file',str(self.source),'--source-line','2','--source-column','14']

    def test_real_source_to_schematic_and_back(self):
        r=self.run_cli(*self.source_flags(),'--source-instance','top.u_b',commands='rtl\nbackward\nsignal\nrtl cell 1\nq\n')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn('Signal     top.u_b.a[4,5,6,7]',r.stdout)
        self.assertIn('declaration:',r.stdout)
        self.assertIn('RTL bits: [4, 5, 6, 7]',r.stdout)
        self.assertIn('Direction  backward',r.stdout)

    def test_repeated_instance_prompt_and_eof(self):
        r=self.run_cli(*self.source_flags(),commands='2\nq\n')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn('Choose RTL/netlist match',r.stdout);self.assertIn('Signal     top.u_b.a',r.stdout)
        r=self.run_cli(*self.source_flags(),commands='')
        self.assertEqual(r.returncode,1);self.assertIn('Ambiguous RTL selection',r.stderr)

    def test_real_legacy_entry_then_source_jump(self):
        cmd=f'trace-rtl {json.dumps(str(self.source))} 2 14 top.u_a\nrtl\nq\n'
        r=self.run_cli('--module','top','--signal-name','y',commands=cmd)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn('Started a new structural trace',r.stdout)
        self.assertIn('Signal     top.u_a.a[4,5,6,7]',r.stdout)

    def test_actual_gate_synthesis_retains_source_provenance(self):
        with AstIndex.from_file(self.base/'ast_source.json') as ast, \
             NetlistJsonParser.from_file(self.base/'netlist.json',yosys_executable=default_yosys_executable()) as parser:
            query=RtlSignalQuery(ast.build_semantic_index(),source_base_dir=self.base)
            resolver=CrossProbeResolver(parser,query)
            graph=parser.start_trace(TraceSelection('top.u_a.a'),'forward')
            parser.trace(graph,graph.root_selection,'forward')
            original=next(c for c in parser.traversed_cells(graph) if c.hierarchy=='top.u_a')
            parser.expand_cell(graph,original.id)
            index=graph.trace_engine.index
            module=index.modules[index.model.instances['top.u_a'].module_type]
            generated=next(n for n in module['cells'] if n.startswith('@gate/'))
            source=resolver.cell_sources('top.u_a:cell:'+generated,graph)
            self.assertTrue(source.references)
            self.assertIn('Synthesis-generated',source.notes[0])
            self.assertNotIn('cross_probe_origin',parser.modules[parser.hierarchy.instances['top.u_a'].module_type]['cells'][original.name].get('attributes',{}))

    def test_grouped_source_config_and_explicit_bit_override(self):
        config={'design':{'workspace':str(self.workspace),'output_dir':str(self.base),'top':'top'},
                'rtl_trace':{'enabled':False,'select':{'file':str(self.source),'line':2,'column':14,'instance':'top.u_a'}},
                'schematic':{'from_rtl':True,'select':{'bits':'5:5'}}}
        path=self.base/'source_config.json';path.write_text(json.dumps(config))
        r=self.run_cli('--config',str(path))
        self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('Signal     top.u_a.a[5]',r.stdout)

    def test_independent_rtl_report_still_works(self):
        r=self.run_cli('--ast','--no-schematic','--source-file',str(self.source),
                       '--source-line','2','--source-column','12','--source-instance','top.u_a')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn('RTL source match 1: top.u_a',r.stdout);self.assertNotIn('Current selection',r.stdout)

    def test_real_indexed_ranges_ascending_and_negative_indices(self):
        output=self.base/'indexed';output.mkdir()
        source=self.workspace/'Indexed.sv'
        lines=['module indexed(input wire [0:7] a, input wire [-1:-4] neg, output wire [1:0] up, dn, output wire n);',
               'assign up = a[2 +: 2];','assign dn = a[5 -: 2];','assign n = neg[-2];','endmodule']
        source.write_text('\n'.join(lines)+'\n')
        with redirect_stdout(io.StringIO()):
            RtlTraceAst(self.workspace,output,top='indexed').generate()
            NetlistGenerator(output,top='indexed').generate(RtlSources(self.workspace,output).prepare())
        with AstIndex.from_file(output/'ast_source.json') as ast, NetlistJsonParser.from_file(output/'netlist.json') as parser:
            query=RtlSignalQuery(ast.build_semantic_index(),source_base_dir=output)
            resolver=CrossProbeResolver(parser,query)
            for line,token,wanted in [(2,'a[',frozenset([2,3])),(3,'a[',frozenset([4,5])),(4,'neg[',frozenset([-2]))]:
                target=resolver.from_source(str(source),line,lines[line-1].index(token)+1).targets[0]
                self.assertEqual(target.selection.bits,wanted)

    def test_real_generate_scope_resolution_and_reverse(self):
        output=self.base/'generated';output.mkdir()
        source=self.workspace/'Generated.sv'
        lines=['module generated(input wire [1:0] a, output wire [1:0] y);',
               'for (genvar i=0; i<2; i++) begin: g',
               '  wire named;','  assign named = a[i];','  assign y[i] = named;','end','endmodule']
        source.write_text('\n'.join(lines)+'\n')
        with redirect_stdout(io.StringIO()):
            RtlTraceAst(self.workspace,output,top='generated').generate()
            NetlistGenerator(output,top='generated').generate(RtlSources(self.workspace,output).prepare())
        with AstIndex.from_file(output/'ast_source.json') as ast, NetlistJsonParser.from_file(output/'netlist.json') as parser:
            query=RtlSignalQuery(ast.build_semantic_index(),source_base_dir=output)
            resolver=CrossProbeResolver(parser,query)
            column=lines[2].index('named')+1
            choices=resolver.from_source(str(source),3,column)
            self.assertEqual({t.selection.signal_id for t in choices.targets},
                             {'generated.g[0].named','generated.g[1].named'})
            selected=resolver.from_source(str(source),3,column,scope='generated.g[1]').targets[0].selection
            refs=resolver.signal_sources(selected).references
            self.assertTrue(any(r.kind=='declaration' and r.name=='generated.g[1].named' for r in refs))


if __name__=='__main__':
    unittest.main()
