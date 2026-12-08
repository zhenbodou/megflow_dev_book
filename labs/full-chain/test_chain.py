import json
from pathlib import Path
import tempfile
import unittest
from chain import Frame, preprocess, infer, postprocess, iou, Alarm, Tracker, decode, run
from service import analyze

class Tests(unittest.TestCase):
    def frame(self,n=0,pts=0,stream='a'):
        return Frame(bytes([255,0,0]*4),2,2,6,n,pts,stream)
    def test_stride_padding(self):
        f=Frame(bytes([255,0,0,99,99,99,0,0,255,88,88,88]),1,2,6,0,0)
        self.assertEqual(f.rgb(0,1),(0,0,255))
        self.assertRaises(ValueError,Frame,b'bad',2,2,6,0,0)
    def test_rgb_nchw(self):
        t,m=preprocess(self.frame(),2,2)
        self.assertEqual(t[:4],[1]*4);self.assertEqual(t[8:],[0]*4)
        self.assertEqual(len(infer(t,m)),2);self.assertEqual(infer(t,m,True),[])
    def test_restore_nms_and_threshold(self):
        f=self.frame();t,m=preprocess(f,4,8)
        out=postprocess(infer(t,m),m,f,threshold=.8)
        self.assertEqual(len(out),1);self.assertEqual(out[0]['box'],[0,0,2,2])
        self.assertEqual(postprocess(infer(t,m),m,f,.99),[])
    def test_nonfinite(self):
        _,m=preprocess(self.frame());p=[{'box':[0,0,1,1],'score':float('nan'),'class':'r'}]
        self.assertEqual(postprocess(p,m,self.frame()),[])
    def test_iou(self):
        self.assertEqual(iou([0,0,2,2],[0,0,2,2]),1)
        self.assertEqual(iou([0,0,1,1],[1,1,2,2]),0)
    def test_tracker_streams(self):
        t=Tracker();d=[{'box':[0,0,2,2],'score':.95,'class':'r'}]
        a=t.update('a',d)[0]['id'];self.assertEqual(t.update('a',d)[0]['id'],a)
        self.assertNotEqual(t.update('b',d)[0]['id'],a)
    def test_alarm_boundaries(self):
        a=Alarm();d=[{'id':1,'box':[0,0,2,2],'score':.95}]
        self.assertEqual(a.update(self.frame(0,0),d),[])
        self.assertEqual(a.update(self.frame(1,.25),d),[])
        self.assertEqual(len(a.update(self.frame(2,.5),d)),1)
        self.assertEqual(a.update(self.frame(2,.5),d),[])
        self.assertEqual(a.update(self.frame(3,.75,'b'),d),[])
        a.close('a');self.assertFalse(any(k[0]=='a' for k in a.states))
    def test_absence_and_revision_reset(self):
        a=Alarm();d=[{'id':1,'box':[0,0,2,2],'score':1}]
        a.update(self.frame(0,0),d);a.update(self.frame(1,.25),[])
        self.assertEqual(a.update(self.frame(2,.5),d),[])
        self.assertEqual(a.update(self.frame(3,.75),d,revision=2),[])
    def test_service_validation(self):
        r={'pipeline':'red-image','request_id':'req-1','rgb':[255,0,0],'width':1,'height':1}
        self.assertEqual(analyze(r)['request_id'],'req-1')
        self.assertRaises(ValueError,analyze,dict(r,pipeline='missing'))
        self.assertRaises(ValueError,analyze,dict(r,rgb=[True,0,0]))
    def test_actual_video_and_faults(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            self.assertEqual(run(path),{'frames':12,'raw_proposals':16,'detections':8,'alarms':2})
            self.assertEqual(len(list(decode(path/'annotated.mkv'))),12)
            self.assertTrue((path/'alarm.png').read_bytes().startswith(b'\x89PNG'))
            rows=[json.loads(x) for x in (path/'results.jsonl').read_text().splitlines()]
            self.assertEqual([r['sequence'] for r in rows if r['alarms']],[4,8])
            self.assertEqual(rows[2]['detections'][0]['box'],[16,12,40,32])
            self.assertEqual(run(path,'color')['raw_proposals'],0)
            self.assertFalse((path/'alarm.png').exists())
            summary=run(path,'threshold');self.assertEqual(summary['raw_proposals'],16)
            self.assertEqual(summary['detections'],0)

if __name__=='__main__':unittest.main()
