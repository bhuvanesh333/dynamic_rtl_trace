"""Small hand-wired examples validate the independent reference's expectations."""
import unittest
from verify_level1_schematic import Schematic


def circuit(kind='$and'):
    names={'a': [2,3], 'b': [4,5], 'y': [6,7]}
    return {'modules': {'top': {
        'ports': {n:dict(bits=b,direction='output' if n=='y' else 'input') for n,b in names.items()},
        'netnames': {n:dict(bits=b,hide_name=0) for n,b in names.items()},
        'cells': {'gate':dict(type=kind,connections={'A':[2,3],'B':[4,5],'Y':[6,7]},
                              port_directions={'A':'input','B':'input','Y':'output'})}}}}


class ReferenceTests(unittest.TestCase):
    def test_and_backward_lane(self):
        expected=Schematic(circuit(),'top').expected('top.y',{1},'backward')
        self.assertEqual(expected,{('top.a','top:cell:gate','through_cell'):{(1,1)},
                                   ('top.b','top:cell:gate','through_cell'):{(1,1)}})

    def test_and_forward_lane(self):
        expected=Schematic(circuit(),'top').expected('top.a',{0},'forward')
        self.assertEqual(expected,{('top.y','top:cell:gate','through_cell'):{(0,0)}})

    def test_conservative_arithmetic_is_explicit(self):
        expected=Schematic(circuit('$add'),'top').expected('top.y',{0},'backward')
        self.assertEqual(expected[('top.a','top:cell:gate','through_cell')],{(0,0),(0,1)})

    def test_missing_or_crossed_lane_is_detectable(self):
        expected=Schematic(circuit(),'top').expected('top.y',{0},'backward')
        crossed={('top.a','top:cell:gate','through_cell'):{(0,1)},
                 ('top.b','top:cell:gate','through_cell'):{(0,0)}}
        self.assertNotEqual(expected,crossed)
        self.assertNotEqual(expected,{})

    def test_direct_literal_is_scoped_and_terminal(self):
        raw={'modules':{'top':{'ports':{'y':{'bits':['1'],'direction':'output'}},'cells':{}}}}
        oracle=Schematic(raw,'top')
        self.assertEqual(oracle.expected('top.y',{0},'backward'),
                         {('top.y:bit:0:const:1',None,'constant'):{(0,0)}})
        self.assertEqual(oracle.endpoints('top.y',{0},'backward'),
                         {('top.y:bit:0:const:1',frozenset({0}))})


if __name__=='__main__': unittest.main()
