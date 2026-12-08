"""Execute the actual incremental Python snippets included in lessons 4..11."""
from pathlib import Path
import re,tempfile
from workshop import HEADER
ROOT=Path(__file__).resolve().parents[1]
namespace={'__name__':'walkthrough'};exec(HEADER,namespace)
with tempfile.TemporaryDirectory() as folder:
    video=Path(folder)/'fixture.mkv'
    for lesson in range(4,12):
        doc=ROOT/f'src/walkthrough/{lesson:02d}-lesson.md'
        for relative,start,end in re.findall(r'\{\{#include\s+([^}:]+):(\d+):(\d+)\}\}',doc.read_text()):
            source=doc.parent/relative
            snippet='\n'.join(source.read_text().splitlines()[int(start)-1:int(end)])+'\n'
            exec(compile(snippet,str(doc),'exec'),namespace)
        if lesson==4:
            Frame=namespace['Frame'];f=Frame(bytes([255,0,0,99,99,99,0,0,255,88,88,88]),1,2,6,0,0)
            assert f.rgb(0,1)==(0,0,255)
        if lesson==5:
            namespace['fixture'](video);frames=list(namespace['decode'](video));assert len(frames)==12
            f=frames[2];assert f.rgb(16,12)==(255,0,0)
        if lesson==6:
            tensor,t=namespace['preprocess'](f);assert t['top']==4 and len(tensor)==3072
        if lesson==7:
            raw=namespace['infer'](tensor,t);assert raw[0]['box']==[8,10,20,20]
        if lesson==8:
            out=namespace['postprocess'](raw,t,f,threshold=.8);assert len(out)==1 and out[0]['box']==[16,12,40,32]
        if lesson==9:
            tracker=namespace['Tracker']();assert tracker.update('a',out)[0]['id']==tracker.update('a',out)[0]['id']
        if lesson==10:
            alarm=namespace['Alarm']();assert alarm.update(frames[0],[])==[]
        if lesson==11:
            assert namespace['run'](Path(folder)/'result')=={'frames':12,'raw_proposals':16,'detections':8,'alarms':2}
        print('actual lesson snippet behavior passed:',lesson)
