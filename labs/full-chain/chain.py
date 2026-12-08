"""CPU video teaching chain. Color detector, NOT a neural network or production tracker."""
from dataclasses import dataclass
from pathlib import Path
import argparse
import json
import math
import subprocess

W, H, FPS = 64, 48, 4


def command(args, **kw):
    return subprocess.run(args, check=True, capture_output=True, **kw).stdout


@dataclass(frozen=True)
class Frame:
    data: bytes
    width: int
    height: int
    stride: int
    sequence: int
    pts: float
    stream: str = 'camera-1'

    def __post_init__(self):
        if self.width <= 0 or self.height <= 0 or self.stride < self.width * 3:
            raise ValueError('invalid dimensions/stride')
        if len(self.data) != self.stride * self.height:
            raise ValueError('buffer length mismatch')
        if self.sequence < 0 or not math.isfinite(self.pts) or self.pts < 0:
            raise ValueError('invalid frame identity')

    def rgb(self, x, y):
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError('pixel outside display')
        i = y * self.stride + x * 3
        return tuple(self.data[i:i+3])


def fixture(path):
    """12 frames, red rectangle on frames 2..9; lossless FFV1 in Matroska."""
    data = bytearray()
    for n in range(12):
        for y in range(H):
            for x in range(W):
                data.extend((255, 0, 0) if 2 <= n <= 9 and 16 <= x < 40 and 12 <= y < 32 else (0, 0, 0))
    command(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'rgb24',
             '-video_size', f'{W}x{H}', '-framerate', str(FPS), '-i', 'pipe:0',
             '-c:v', 'ffv1', str(path)], input=bytes(data))


def decode(path):
    # This fixture has fixed dimensions/rate. Production must probe and preserve decoded PTS.
    meta = json.loads(command(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                              '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'json', str(path)]))['streams'][0]
    if (meta['width'], meta['height'], meta['r_frame_rate']) != (W, H, '4/1'):
        raise ValueError('teaching decoder only accepts 64x48 CFR 4fps fixture')
    data = command(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:v:0', '-f', 'rawvideo',
                    '-pix_fmt', 'rgb24', 'pipe:1'])
    size = W * H * 3
    if len(data) % size:
        raise ValueError('truncated decoded frame')
    for n in range(len(data)//size):
        yield Frame(data[n*size:(n+1)*size], W, H, W*3, n, n/FPS)


def preprocess(frame, tw=32, th=32):
    """Nearest resize + letterbox + RGB float NCHW; return actual sx/sy and padding."""
    if tw <= 0 or th <= 0:
        raise ValueError('invalid tensor size')
    scale = min(tw/frame.width, th/frame.height)
    rw, rh = max(1, round(frame.width*scale)), max(1, round(frame.height*scale))
    left, top = (tw-rw)//2, (th-rh)//2
    tensor = [0.0] * (3*tw*th)
    for y in range(rh):
        for x in range(rw):
            rgb = frame.rgb(min(frame.width-1, x*frame.width//rw), min(frame.height-1, y*frame.height//rh))
            for c in range(3):
                tensor[c*tw*th + (y+top)*tw+x+left] = rgb[c]/255.0
    return tensor, {'sx': rw/frame.width, 'sy': rh/frame.height, 'left': left, 'top': top, 'tw': tw, 'th': th}


def infer(tensor, transform, swap_rb=False):
    """Threshold red pixels; bounding box in half-open model coordinates. No learned model."""
    tw, th = transform['tw'], transform['th']
    red, blue = (2, 0) if swap_rb else (0, 2)
    points = [(x,y) for y in range(th) for x in range(tw)
              if tensor[red*tw*th+y*tw+x] > .8 and tensor[blue*tw*th+y*tw+x] < .2]
    if not points:
        return []
    xs, ys = zip(*points)
    b = [min(xs), min(ys), max(xs)+1, max(ys)+1]
    # Deliberate duplicate proposal to demonstrate NMS.
    return [{'box':b, 'score':.95, 'class':'red-object'}, {'box':b[:], 'score':.85, 'class':'red-object'}]


def iou(a, b):
    area = lambda v: max(0, v[2]-v[0])*max(0, v[3]-v[1])
    overlap = [max(a[0],b[0]), max(a[1],b[1]), min(a[2],b[2]), min(a[3],b[3])]
    inter = area(overlap)
    union = area(a)+area(b)-inter
    return inter/union if union else 0.0


def postprocess(proposals, t, frame, threshold=.9, nms=.5):
    if not 0 <= threshold <= 1 or not 0 <= nms <= 1:
        raise ValueError('invalid threshold')
    candidates=[]
    for p in proposals:
        if not math.isfinite(p['score']) or p['score'] < threshold:
            continue
        x1,y1,x2,y2=p['box']
        if not all(math.isfinite(v) for v in p['box']):
            continue
        b=[max(0,min(frame.width,(x1-t['left'])/t['sx'])),
           max(0,min(frame.height,(y1-t['top'])/t['sy'])),
           max(0,min(frame.width,(x2-t['left'])/t['sx'])),
           max(0,min(frame.height,(y2-t['top'])/t['sy']))]
        if b[2]>b[0] and b[3]>b[1]:
            candidates.append(dict(p, box=b))
    kept=[]
    for p in sorted(candidates, key=lambda p:-p['score']):
        if all(p['class']!=k['class'] or iou(p['box'],k['box'])<=nms for k in kept):
            kept.append(p)
    return kept


class Tracker:
    """Greedy single-frame IoU association; no occlusion prediction or re-identification."""
    def __init__(self):
        self.previous={}; self.next=1

    def update(self, stream, detections):
        old=self.previous.get(stream, [])
        used=set(); out=[]
        for d in detections:
            eligible=[(iou(d['box'],p['box']),p) for p in old
                      if p['id'] not in used and p['class']==d['class']]
            score,p=max(eligible,key=lambda q:q[0]) if eligible else (0,None)
            if score>.3:
                identity=p['id']; used.add(identity)
            else:
                identity=self.next; self.next+=1
            out.append(dict(d,id=identity))
        self.previous[stream]=out
        return out


class Alarm:
    def __init__(self, duration=.5, cooldown=1.0):
        if not all(math.isfinite(x) and x>=0 for x in (duration,cooldown)):
            raise ValueError('invalid alarm timing')
        self.states={}; self.last={}; self.duration=duration; self.cooldown=cooldown

    def update(self, frame, items, roi=(0,0,64,48), revision=1):
        # Source is ordered. Duplicate/late PTS is ignored; active state expires on absence/gap.
        old=self.last.get(frame.stream)
        if old and (frame.sequence<=old[0] or frame.pts<=old[1]):
            return []
        self.last[frame.stream]=(frame.sequence,frame.pts)
        active=set(); events=[]
        for item in items:
            b=item['box']; cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2
            if not roi[0]<=cx<roi[2] or not roi[1]<=cy<roi[3]:
                continue
            key=(frame.stream,revision,item['id']); active.add(key)
            state=self.states.get(key)
            if state is None or frame.pts-state['last']>.3:
                state={'since':frame.pts,'alarm':None,'last':frame.pts}
            state['last']=frame.pts
            if frame.pts-state['since']>=self.duration and (state['alarm'] is None or frame.pts-state['alarm']>=self.cooldown):
                events.append({'event':'RED_OBJECT','track':item['id'],'box':b,'score':item['score']})
                state['alarm']=frame.pts
            self.states[key]=state
        self.states={k:v for k,v in self.states.items() if k[0]!=frame.stream or k in active}
        return events

    def close(self, stream):
        self.states={k:v for k,v in self.states.items() if k[0]!=stream}
        self.last.pop(stream,None)


def draw(frame, items):
    data=bytearray(frame.data)
    for item in items:
        x1,y1,x2,y2=map(int,item['box'])
        for y in range(max(0,y1),min(frame.height,y2)):
            for x in range(max(0,x1),min(frame.width,x2)):
                if x in (x1,x2-1) or y in (y1,y2-1):
                    i=y*frame.stride+x*3; data[i:i+3]=bytes((0,255,0))
    return bytes(data)


def run(out, fault='none'):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    fixture(out/'input.mkv')
    tracker,alarm=Tracker(),Alarm()
    records=[]; annotated=[]; snapshot=None
    for frame in decode(out/'input.mkv'):
        tensor,t=preprocess(frame)
        raw=infer(tensor,t,swap_rb=fault=='color')
        detections=postprocess(raw,t,frame,threshold=.99 if fault=='threshold' else .9)
        tracks=tracker.update(frame.stream,detections)
        events=alarm.update(frame,tracks)
        pixels=draw(frame,tracks); annotated.append(pixels)
        if events and snapshot is None: snapshot=pixels
        records.append({'stream':frame.stream,'sequence':frame.sequence,'pts_seconds':frame.pts,
                        'revision':1,'raw_count':len(raw),'detections':tracks,'alarms':events})
        if frame.sequence==2:
            (out/'tensor.json').write_text(json.dumps({'layout':'NCHW','shape':[1,3,32,32],'transform':t,'data':tensor}))
    tracker.previous.pop('camera-1',None); alarm.close('camera-1')
    (out/'results.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in records))
    command(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}',
             '-framerate',str(FPS),'-i','pipe:0','-c:v','ffv1',str(out/'annotated.mkv')],input=b''.join(annotated))
    # No alarms -> no screenshot. Remove stale artifact from an earlier run.
    (out/'alarm.png').unlink(missing_ok=True)
    if snapshot is not None:
        command(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}',
                 '-i','pipe:0','-frames:v','1',str(out/'alarm.png')],input=snapshot)
    summary={'frames':len(records),'raw_proposals':sum(r['raw_count'] for r in records),
             'detections':sum(len(r['detections']) for r in records),'alarms':sum(len(r['alarms']) for r in records)}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)); return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',required=True); p.add_argument('--fault',choices=['none','color','threshold'],default='none')
    a=p.parse_args(); print(json.dumps(run(a.out,a.fault)))
