"""Create a learner file or recover an explicit reference checkpoint."""
from pathlib import Path
import argparse
import ast
import runpy
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'labs/full-chain/chain.py'
STAGES={'frame':{'Frame'},'decode':{'Frame','command','fixture','decode'},
        'preprocess':{'Frame','command','fixture','decode','preprocess'},
        'infer':{'Frame','command','fixture','decode','preprocess','infer'},
        'postprocess':{'Frame','command','fixture','decode','preprocess','infer','iou','postprocess'},
        'alarm':{'Frame','command','fixture','decode','preprocess','infer','iou','postprocess','Tracker','Alarm'},
        'complete':{'Frame','command','fixture','decode','preprocess','infer','iou','postprocess','Tracker','Alarm','draw','run'}}
HEADER='''from dataclasses import dataclass
from pathlib import Path
import argparse
import json
import math
import subprocess

W, H, FPS = 64, 48, 4

'''
def checkpoint(stage):
    source=SOURCE.read_text();lines=source.splitlines(keepends=True);chunks=[]
    for node in ast.parse(source).body:
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name in STAGES[stage]:
            start=min([node.lineno]+[d.lineno for d in getattr(node,'decorator_list',[])])-1
            chunks.append(''.join(lines[start:node.end_lineno]))
    return HEADER+'\n\n'.join(chunks)+'\n'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['start','solution','compare'])
    p.add_argument('--dest',type=Path,required=True);p.add_argument('--through',choices=STAGES,default='complete')
    a=p.parse_args()
    if a.action=='start':
        if a.dest.exists():p.error('learner file already exists; refusing to overwrite')
        a.dest.parent.mkdir(parents=True,exist_ok=True);a.dest.write_text(HEADER+'# 第4课从这里写Frame，随后按课添加函数。\n')
        print('created blank learner file:',a.dest)
    elif a.action=='solution':
        a.dest.parent.mkdir(parents=True,exist_ok=True)
        if a.dest.exists():
            backup=a.dest.with_suffix(a.dest.suffix+'.before-solution')
            if backup.exists():p.error('backup already exists; preserve or rename it before restoring another checkpoint')
            backup.write_bytes(a.dest.read_bytes())
        a.dest.write_text(checkpoint(a.through));print('restored REFERENCE checkpoint:',a.through)
    else:
        # init_globals avoids invoking an optional learner __main__ block during load.
        m=runpy.run_path(str(a.dest),run_name='learner_compare')
        with tempfile.TemporaryDirectory() as out:
            result=m['run'](out)
            assert result=={'frames':12,'raw_proposals':16,'detections':8,'alarms':2},result
        print('complete baseline behavior passed; run boundary tests separately')
if __name__=='__main__':main()
