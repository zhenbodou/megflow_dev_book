"""Exercise the real loopback HTTP server, including request/response failures."""
from pathlib import Path
import json,subprocess,sys,urllib.request,urllib.error
r=Path(__file__).resolve().parents[1]
p=subprocess.Popen([sys.executable,str(r/'labs/full-chain/service.py'),'--port','0'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
    line=p.stdout.readline().strip()
    if not line.startswith('listening on '):
        raise RuntimeError('HTTP server did not start: '+p.stderr.read()[-2000:])
    base='http://'+line.removeprefix('listening on ')
    def request(body,path='/analyze'):
        q=urllib.request.Request(base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(q,timeout=5) as response:return response.status,json.load(response)
        except urllib.error.HTTPError as error:
            return error.code,error.read()
    body={'pipeline':'red-image','request_id':'req-1','width':1,'height':1,'rgb':[255,0,0]}
    code,result=request(body);assert code==200 and result['request_id']=='req-1' and result['detections'][0]['box']==[0,0,1,1]
    for change in [{'pipeline':'missing'},{'rgb':[True,0,0]},{'width':0},{'rgb':[0]},{'request_id':''}]:
        assert request(dict(body,**change))[0]==400
    assert request(body,'/unknown')[0]==404
    print('HTTP integration: valid identity/box, five input rejections, unknown route passed')
finally:
    p.terminate();p.wait(timeout=5)
