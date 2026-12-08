"""Run the compiled one-road binary through real codec and inspect all artifacts."""
from pathlib import Path
import argparse,json,subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument('binary',type=Path);args=p.parse_args()
with tempfile.TemporaryDirectory(prefix='one-road-artifacts-') as folder:
 out=Path(folder);result=subprocess.run([str(args.binary),str(out/'good')],capture_output=True,text=True,timeout=45)
 assert result.returncode==0,(result.stdout,result.stderr)
 summary=json.loads((out/'good/summary.json').read_text())
 assert summary=={'frames':12,'raw_proposals':16,'detections':8,'alarms':2},summary
 rows=[json.loads(x) for x in (out/'good/results.jsonl').read_text().splitlines()]
 assert [r['sequence'] for r in rows]==list(range(12))
 assert all(r['stream']=='camera-1' and r['pts_ms']==r['sequence']*250 for r in rows)
 assert [r['sequence'] for r in rows if r['alarmEvents']]==[4,8]
 for row in rows:
  uri=row['image_uri']
  if not row['alarmEvents']:assert uri is None;continue
  assert row['alarmEvents'][0]['bbox']==[16,12,40,32]
  image=out/'good'/uri;assert image.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
  probe=subprocess.run(['ffprobe','-v','error','-show_entries','stream=width,height','-of','json',str(image)],capture_output=True,text=True,check=True)
  assert json.loads(probe.stdout)['streams'][0]=={'width':64,'height':48}
 # The wrong graph still preserves identity and drains before returning an explicit error.
 bad=out/'bad.flow';bad.write_text('model:Inference\npre:Preprocess\noutput:Export\n')
 result=subprocess.run([str(args.binary),str(out/'bad'),str(bad)],capture_output=True,text=True,timeout=45)
 assert result.returncode!=0 and 'missing tensor' in result.stderr,(result.stdout,result.stderr)
 assert not(out/'bad/summary.json').exists()
 print('real codec end-to-end: exact counts, identity, box, URI/PNG; invalid order error and drain passed')
