"""Validate real course behavior and book, retaining per-command evidence."""
from pathlib import Path
import argparse,ast,json,os,re,subprocess,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--group',choices=['all','abi','cpu','runtime','book','framework','warehouse'],default='all');a=p.parse_args()
    records=[]
    def run(label,command):
        t=time.monotonic()
        env=dict(os.environ)
        env.setdefault('MEGFLOW_BUILDING_ROOT','/data/algorithm_warehouse/megflow-building-std')
        env.setdefault('MEGFLOW_STAND_ROOT','/data/code/megflow_stand')
        result=subprocess.run(command,cwd=ROOT,text=True,capture_output=True,env=env)
        records.append({'label':label,'command':command,'exit':result.returncode,'seconds':round(time.monotonic()-t,3),'stdout':result.stdout[-16000:],'stderr':result.stderr[-16000:]})
        print(label, 'PASS' if result.returncode==0 else 'FAIL',flush=True)
        if result.returncode:print(result.stderr[-3000:] or result.stdout[-3000:])
        return result.returncode==0
    with tempfile.TemporaryDirectory(prefix='framework-course-') as folder:
        temp=Path(folder)
        if a.group in ('all','cpu'):
            for directory in ['full-chain','extensions']:
                run(directory+' behavior',[sys.executable,'-m','unittest','discover','-s','labs/'+directory,'-v'])
            run('HTTP request integration',[sys.executable,'scripts/check_http.py'])
            run('incremental lesson code',[sys.executable,'scripts/check_walkthrough.py'])
            run('reference checkpoints',[sys.executable,'scripts/test_checkpoints.py'])
            run('inherited executable labs',[sys.executable,'scripts/run_labs.py'])
        if a.group in ('all','runtime'):
            binary=str(temp/'runtime-tests')
            if run('Rust graph compile',['rustc','--edition=2021','--test','labs/runtime-rust/runtime.rs','-o',binary]):run('Rust graph behavior',[binary])
        if a.group in ('all','abi'):
            for suffix in ('','_sequence'):
                library=temp/'liblesson.so';binary=temp/('client'+suffix)
                if run('ABI compile Rust'+suffix,['rustc','--edition=2021','--crate-type','cdylib','labs/c-abi/sdk'+suffix+'.rs','-o',str(library)]):
                    if run('ABI compile C'+suffix,['cc','-std=c11','-Wall','-Wextra','-Werror','labs/c-abi/client'+suffix+'.c','-L'+str(temp),'-llesson','-Wl,-rpath,'+str(temp),'-o',str(binary)]):
                        run('ABI callback lifecycle'+suffix,[str(binary)])
        if a.group in ('all','framework','warehouse'):
            if a.group in ('all','framework'):
                for label,script in [
                    ('real MegFlow node lab','labs/megflow-node/run_lab.sh'),
                    ('real pplcore-rs filter lab','labs/pplcore-rs-filter/run_lab.sh'),
                    ('real pplcore-std Filler lab','labs/pplcore-std-filler/run_lab.sh'),
                    ('real MMCV C harness lab','labs/mmcv-c-harness/run_lab.sh'),
                    ('real Glider pipeline lab','labs/glider-pipeline/run_lab.sh'),
                ]:
                    run(label,['bash',script])
            if a.group in ('all','warehouse'):
                if os.environ.get('BOOK_PYTHON'):
                    run('real warehouse slice lab',['bash','labs/warehouse-slice/run_lab.sh'])
                else:
                    print('SKIP real warehouse slice lab (set BOOK_PYTHON)',flush=True)
                    records.append({'label':'real warehouse slice lab','command':[],'exit':0,'seconds':0.0,'stdout':'','stderr':'','skipped':True,'reason':'BOOK_PYTHON not set'})
        if a.group in ('all','book'):
            run('navigation and include targets',[sys.executable,'scripts/check_course.py'])
            run('walkthrough source hashes',[sys.executable,'scripts/source_walk.py','all','--check','meta/walkthrough-sources.json'])
            run('inherited source anchors',[sys.executable,'scripts/check_sources.py','--strict'])
            if run('mdBook build',['mdbook','build']):run('rendered HTML links/fragments',[sys.executable,'scripts/check_html.py'])
    report={'scope':'book and CPU teaching experiments, not framework/device integration','group':a.group,'python':sys.version,'records':records}
    (ROOT/'meta'/('course-validation-'+a.group+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(sum(r['exit']==0 for r in records),'passed,',sum(r['exit']!=0 for r in records),'failed')
    return int(any(r['exit']!=0 for r in records))
if __name__=='__main__':raise SystemExit(main())
