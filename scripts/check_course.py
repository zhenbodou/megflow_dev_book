"""Validate the one-road navigation and include ranges, not educational mastery."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[1];S=R/'src';errors=[]
text=(S/'SUMMARY.md').read_text();targets=re.findall(r'\]\(([^)]+)\)',text)
if len(targets)!=46:errors.append(f'expected 46 navigation targets, got {len(targets)}')
if len(set(targets))!=len(targets):errors.append('duplicate navigation')
ordered=[x for x in targets if x.startswith('chain/')]
if ordered!=[f'chain/{i:02d}.md' for i in range(1,41)]:errors.append('chapters must be exactly 1..40 in execution order')
for target in targets:
 if not(S/target).is_file():errors.append('missing '+target)
for p in S.rglob('*.md'):
 t=p.read_text()
 if len(re.findall(r'^```',t,re.M))%2:errors.append('unbalanced fences '+str(p))
 for m in re.finditer(r'\{\{#include\s+([^}:]+)(?::(\d+):(\d+))?\}\}',t):
  f=(p.parent/m[1]).resolve()
  if not f.is_file():errors.append('missing include '+str(f));continue
  if m[2] and not 1<=int(m[2])<=int(m[3])<=len(f.read_text().splitlines()):errors.append('invalid include range '+str(p))
 for shell in re.findall(r'```bash\n(.*?)\n```',t,re.S):
  result=subprocess.run(['bash','-n'],input=shell,text=True,capture_output=True)
  if result.returncode:errors.append('shell syntax '+str(p)+': '+result.stderr)
 if p.parent.name=='chain':
  for key in ['先把需要的概念','读真实源码','接着实现自己的','预期结果','做错一次']:
   if key not in t:errors.append('missing component '+str(p)+': '+key)
if (R/'AUTHORING_PROMPT.md').read_text()!=(S/'prompt.md').read_text():errors.append('prompt drift')
data=json.loads((R/'meta/one-road-sources.json').read_text())['entries']
if [x['chapter'] for x in data]!=list(range(1,41)):errors.append('source sequence mismatch')
for e in data:
 p=Path(e['root'])/e['path']
 if not p.is_file():errors.append('source missing '+str(p));continue
 source=p.read_bytes()
 if hashlib.sha256(source).hexdigest()!=e['sha256']:errors.append('source changed '+str(p))
 excerpt='\n'.join(source.decode().splitlines()[e['start']-1:e['end']])+'\n'
 if (S/f'snippets/{e["chapter"]:02d}.txt').read_text()!=excerpt:errors.append('excerpt drift '+str(p))
for e in errors:print('FAIL',e)
print(f'ONE ROAD: {len(ordered)} ordered chapters, {len(data)} source anchors, {len(targets)} targets, {len(errors)} errors')
raise SystemExit(bool(errors))
