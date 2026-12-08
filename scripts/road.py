"""Tools for the one growing Rust project; source inspection and explicit answer recovery."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
WORKSPACE=ROOT/'labs/one-road'
CRATES=['mini-flow','mini-vision','mini-rules','mini-service','mini-warehouse']
def main():
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
 a=sub.add_parser('start');a.add_argument('--dest',type=Path,required=True)
 a=sub.add_parser('source');a.add_argument('chapter',type=int);a.add_argument('--full',action='store_true')
 a=sub.add_parser('reveal');a.add_argument('--dest',type=Path,required=True);a.add_argument('--crate',choices=CRATES,required=True)
 a=sub.add_parser('test');a.add_argument('--dest',type=Path,required=True);a.add_argument('--crate',choices=CRATES)
 args=p.parse_args()
 if args.action=='start':
  if args.dest.exists():p.error('destination exists; keep your work and choose a fresh path')
  args.dest.mkdir(parents=True);shutil.copyfile(WORKSPACE/'Cargo.toml',args.dest/'Cargo.toml')
  for crate in CRATES:
   d=args.dest/crate/'src';d.mkdir(parents=True);shutil.copyfile(WORKSPACE/crate/'Cargo.toml',d.parent/'Cargo.toml')
   (d/'lib.rs').write_text('// 在这里按正文逐步实现。本工具没有复制参考实现。\n')
  print('created five EMPTY learner crates:',args.dest)
 elif args.action=='source':
  entries=json.loads((ROOT/'meta/one-road-sources.json').read_text())['entries']
  e=next((x for x in entries if x['chapter']==args.chapter),None)
  if not e:p.error('chapter must be 1..40')
  override=os.environ.get('ONE_ROAD_'+e['repo'].upper().replace('-','_')+'_ROOT')
  source=Path(override or e['root'])/e['path'];data=source.read_bytes();lines=data.decode().splitlines()
  print(source,'sha256='+hashlib.sha256(data).hexdigest())
  if hashlib.sha256(data).hexdigest()!=e['sha256']:print('WARNING: source changed after this book snapshot; revisit the explanation')
  start=next(i for i,line in enumerate(lines) if e['anchor'] in line)
  begin,end=(0,len(lines)) if args.full else (start,min(len(lines),start+40))
  for i in range(begin,end):print(f'{i+1:5} {lines[i]}')
 elif args.action=='reveal':
  if not (args.dest/'Cargo.toml').is_file():p.error('run start first')
  target=args.dest/args.crate
  backup=args.dest/'recovery-backups'/f'{args.crate}-{time.time_ns()}'
  backup.parent.mkdir(exist_ok=True);shutil.copytree(target,backup)
  shutil.copytree(WORKSPACE/args.crate,target,dirs_exist_ok=True)
  shutil.copyfile(WORKSPACE/'graph.flow',args.dest/'graph.flow')
  print('copied REFERENCE answer for',args.crate,'; your previous files saved in',backup)
 else:
  command=['cargo','test','--offline','--manifest-path',str(args.dest/'Cargo.toml')]
  if args.crate:command+=['-p',args.crate]
  raise SystemExit(subprocess.run(command).returncode)
if __name__=='__main__':main()
