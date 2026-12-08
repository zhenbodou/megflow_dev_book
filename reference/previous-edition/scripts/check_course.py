from pathlib import Path
import re
R=Path(__file__).resolve().parents[1];S=R/'src'
errors=[]
summary=(S/'SUMMARY.md').read_text()
targets=re.findall(r'\]\(([^)]+)\)',summary)
for target in targets:
    if not (S/target).is_file():errors.append('missing SUMMARY target '+target)
if len(set(targets))!=len(targets):errors.append('duplicate SUMMARY targets')
for p in S.rglob('*.md'):
    text=p.read_text()
    if len(re.findall(r'^```',text,re.M))%2:errors.append('unbalanced fences '+str(p))
    for target in re.findall(r'\{\{#include\s+([^}:]+)(?::[^}]+)?\}\}',text):
        if not (p.parent/target).is_file():errors.append('missing include '+str(p)+': '+target)
lessons=sorted((S/'walkthrough').glob('[0-9][0-9]-lesson.md'))
if len(lessons)!=30:errors.append('expected 30 guided lessons')
for p in lessons:
    for required in ['本节成品','前置与起点','一步一步做','故意做错一次','修复与验收','对照真实源码']:
        if required not in p.read_text():errors.append('missing lesson component '+str(p))
    if len(p.read_text())<1000:errors.append('short lesson '+str(p))
if (R/'AUTHORING_PROMPT.md').read_text()!=(S/'authoring-prompt.md').read_text():errors.append('prompt copy drift')
for e in errors:print('FAIL',e)
print('course navigation targets:',len(targets),'guided lessons:',len(lessons),'errors:',len(errors))
raise SystemExit(bool(errors))
