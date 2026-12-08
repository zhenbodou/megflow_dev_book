import unittest
from extensions import ColorBackend,NullBackend,process,keyed_batch,load_rule,analyze_revision
from chain import Frame
class Tests(unittest.TestCase):
    def red(self):return Frame(bytes([255,0,0]),1,1,3,0,0)
    def test_backends(self):
        self.assertEqual(len(process(self.red(),ColorBackend())),1)
        self.assertEqual(process(self.red(),NullBackend()),[])
    def test_revision(self):
        r={'pipeline':'red-image','request_id':'r','width':1,'height':1,'rgb':[255,0,0],'revision':2}
        self.assertEqual(analyze_revision(r)['revision'],2)
        for value in [0,-1,True,None,'2']:
            self.assertRaises(ValueError,analyze_revision,dict(r,revision=value))
    def test_batch_identity(self):
        black=Frame(bytes([0,0,0]),1,1,3,0,0)
        a=('a',0,1);b=('b',0,1)
        result=keyed_batch([(a,self.red()),(b,black)],ColorBackend())
        self.assertEqual(result[b],[]);self.assertEqual(len(result[a]),1)
        self.assertRaises(ValueError,keyed_batch,[(a,self.red()),(a,black)],ColorBackend())
    def test_rule(self):
        rule={'event':'RED_OBJECT','target':'object','class':'red-object','score':.9,'duration':.5,'cooldown':1,'roi':[0,0,64,48]}
        self.assertEqual(load_rule(rule),rule)
        for change in [{'score':float('nan')},{'duration':True},{'roi':[0,0,48,64]},{'event':'wrong'}]:
            self.assertRaises(ValueError,load_rule,dict(rule,**change))
if __name__=='__main__':unittest.main()
