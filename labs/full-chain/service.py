"""Loopback teaching HTTP image endpoint. Not Glider gRPC or a production server."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import argparse
import json
from chain import Frame, preprocess, infer, postprocess


def analyze(request):
    if not isinstance(request,dict) or request.get('pipeline')!='red-image':
        raise ValueError('unknown pipeline')
    if not isinstance(request.get('request_id'),str) or not request['request_id']:
        raise ValueError('request_id required')
    pixels=request.get('rgb')
    if not isinstance(pixels,list) or not pixels or len(pixels)>3*64*48 or any(type(v) is not int or not 0<=v<=255 for v in pixels):
        raise ValueError('invalid rgb')
    w,h=request.get('width'),request.get('height')
    if type(w) is not int or type(h) is not int or not 1<=w<=64 or not 1<=h<=48:
        raise ValueError('invalid dimensions')
    frame=Frame(bytes(pixels),w,h,w*3,0,0)
    tensor,t=preprocess(frame)
    detections=postprocess(infer(tensor,t),t,frame)
    return {'request_id':request['request_id'],'pipeline':'red-image','detections':detections}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            if self.path!='/analyze':
                self.send_error(404);return
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=65536: raise ValueError('invalid request size')
            result=analyze(json.loads(self.rfile.read(size)))
            status=200
        except (ValueError,TypeError,KeyError) as exc:
            status=400;result={'error':str(exc)}
        data=json.dumps(result).encode()
        self.send_response(status);self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=18081);args=parser.parse_args()
    server=HTTPServer(('127.0.0.1',args.port),Handler)
    print('listening on 127.0.0.1:'+str(server.server_address[1]),flush=True)
    server.serve_forever()
