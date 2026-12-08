"""Reference answers to guided changes. Teaching behavior, not production inference."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'full-chain'))
from chain import infer,preprocess,postprocess
from service import analyze

class ColorBackend:
    def infer(self,tensor,transform):
        return infer(tensor,transform)

class NullBackend:
    def infer(self,tensor,transform):
        return []

def process(frame,backend):
    tensor,t=preprocess(frame)
    return postprocess(backend.infer(tensor,t),t,frame)

def analyze_revision(request):
    if not isinstance(request,dict):raise ValueError('request must be an object')
    revision=request.get('revision')
    if type(revision) is not int or revision<1:raise ValueError('revision must be positive integer')
    result=analyze(request)
    return dict(result,revision=revision)

def keyed_batch(samples,backend):
    """Samples have explicit (stream,sequence,item_id); completion is deliberately reversed."""
    outputs={}
    for key,frame in reversed(samples):
        if key in outputs:raise ValueError('duplicate sample identity')
        outputs[key]=process(frame,backend)
    return outputs

def load_rule(config):
    required={'event','target','class','score','duration','cooldown','roi'}
    if not isinstance(config,dict) or set(config)!=required:raise ValueError('rule keys mismatch')
    if config['event']!='RED_OBJECT' or config['target']!='object' or config['class']!='red-object':
        raise ValueError('unsupported event/target/class')
    import math
    for key in ('score','duration','cooldown'):
        v=config[key]
        if type(v) not in (int,float) or not math.isfinite(v) or v<0:raise ValueError('invalid '+key)
    if config['score']>1:raise ValueError('invalid score')
    roi=config['roi']
    if not isinstance(roi,list) or len(roi)!=4 or any(type(x) not in (int,float) or not math.isfinite(x) for x in roi):
        raise ValueError('invalid roi')
    if not (0<=roi[0]<roi[2]<=64 and 0<=roi[1]<roi[3]<=48):raise ValueError('roi outside display')
    return dict(config,roi=list(roi))
