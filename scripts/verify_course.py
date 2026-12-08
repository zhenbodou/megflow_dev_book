"""Validate the rewritten single-chain book and Rust workspace."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--group',choices=['all','book','runtime','abi'],default='all');args=p.parse_args();records=[]
 def run(label,command,env=None):
  start=time.monotonic();q=subprocess.run(command,cwd=ROOT,text=True,capture_output=True,env=env)
  records.append({'label':label,'command':command,'exit':q.returncode,'seconds':round(time.monotonic()-start,3),'stdout':q.stdout[-24000:],'stderr':q.stderr[-8000:]})
  print(label,'PASS' if q.returncode==0 else 'FAIL',flush=True)
  if q.returncode:print(q.stderr[-3000:] or q.stdout[-3000:])
  return q.returncode==0
 with tempfile.TemporaryDirectory(prefix='one-road-validation-') as folder:
  temp=Path(folder);env=dict(os.environ);env['CARGO_TARGET_DIR']=str(temp/'target')
  if args.group in ('all','runtime'):
   run('Rust formatting',['cargo','fmt','--manifest-path','labs/one-road/Cargo.toml','--all','--check'],env)
   run('five-crate offline tests',['cargo','test','--offline','--manifest-path','labs/one-road/Cargo.toml'],env)
   for crate, example in [('mini-flow','message_walk'),('mini-vision','pixel_walk'),('mini-rules','time_walk')]:
    run('beginner derivation '+example,['cargo','run','--offline','--manifest-path','labs/one-road/Cargo.toml','-p',crate,'--example',example],env)
   if run('build final application',['cargo','build','--offline','--manifest-path','labs/one-road/Cargo.toml','-p','mini-warehouse'],env):
    run('real encoded ingress to alarm images',[os.sys.executable,'scripts/check_road_behavior.py',str(temp/'target/debug/mini-warehouse')],env)
   learner=temp/'learner'
   if run('blank learner workspace',[os.sys.executable,'scripts/road.py','start','--dest',str(learner)],env):
    run('blank first crate compiles',['cargo','check','--offline','--manifest-path',str(learner/'Cargo.toml'),'-p','mini-flow'],env)
  if args.group in ('all','abi'):
   lib=temp/'liblesson.so';binary=temp/'client'
   if run('Rust ABI compile',['rustc','--edition=2021','--crate-type','cdylib','labs/c-abi/sdk.rs','-o',str(lib)]):
    if run('C ABI compile',['cc','-std=c11','-Wall','-Wextra','-Werror','labs/c-abi/client.c','-L'+str(temp),'-llesson','-Wl,-rpath,'+str(temp),'-o',str(binary)]):
     run('C callback ownership and drain',[str(binary)])
  if args.group in ('all','book'):
   run('finite warehouse graph audit cases',[os.sys.executable,'-m','unittest','discover','-s','labs/warehouse-slice','-p','test_check_card.py','-v'])
   run('single-chain structure, excerpts and shell syntax',[os.sys.executable,'scripts/check_course.py'])
   if run('mdBook build',['mdbook','build']):run('HTML links/assets/fragments',[os.sys.executable,'scripts/check_html.py'])
 report={'edition':'one ordered source-to-output chain','scope':'CPU Rust reference and local book; no production framework/device/gRPC claim','records':records}
 (ROOT/'meta'/('one-road-validation-'+args.group+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2))
 failed=sum(x['exit']!=0 for x in records);print(len(records)-failed,'passed,',failed,'failed');return bool(failed)
if __name__=='__main__':raise SystemExit(main())
