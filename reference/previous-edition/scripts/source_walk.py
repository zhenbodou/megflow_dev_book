"""Print ordered real-source reading entries; record hashes, never imply mastery."""
from pathlib import Path
import argparse,hashlib,json,os
ROOT=Path(__file__).resolve().parents[1]
PATHS={
'megflow':['flow-rs/src/config/parser.rs','flow-rs/src/config/mod.rs','flow-rs/src/node/mod.rs','flow-rs/src/node/shared/runner.rs','flow-rs/src/channel/storage.rs','flow-plugins/src/glider/pipeline.rs'],
'pplcore-rs':['src/general_alarm_v2/v2/filters/mod.rs','src/general_alarm_v2/v2/general_alarm.rs','src/core/alarm.rs','src/nodes/alarm_v2.rs'],
'pplcore-rs-std':['src/nodes/sync_inference.rs','src/models/model/mod.rs','src/models/model/batch_input.rs','src/models/model/data_cache.rs','src/utils/parse/model.rs','src/core/registry.rs','src/models/mod.rs'],
'mmcv':['mmcv-common/include/interface.h','mmcv-common/include/common_struct.h','mmcv-core/src/lib.rs','mmcv-core/src/stream.rs','mmcv-core/src/dispatcher.rs','mmcv-core/src/callback.rs','mmcv-core/src/convert.rs'],
'glider-service':['glider-proto/proto/megsdk_service.proto','glider-proto/proto/megsdk.proto','glider-service/src/service.rs','glider-service/src/stream/global_stream.rs','glider-service/src/pipeline.rs','glider-monitor/src/inference_dump.rs'],
'avrs':['src/demux.rs','src/codec.rs','src/frame.rs','src/registry.rs','src/backend/mavc/codec.rs']}
def source_root(repo):
    # Explicit environment override; otherwise prefer user sibling if that project exists.
    explicit=os.environ.get('MEGFLOW_'+repo.upper().replace('-','_')+'_ROOT')
    sibling=Path('/data/algorithm_warehouse')/repo
    return Path(explicit) if explicit else sibling if sibling.is_dir() else Path(os.environ.get('MEGFLOW_STAND_ROOT','/data/code/megflow_stand'))/repo

def collect():
    entries=[]
    for repo,paths in PATHS.items():
        root=source_root(repo)
        for rel in paths:
            p=root/rel
            if not p.is_file():raise FileNotFoundError(p)
            data=p.read_bytes()
            entries.append({'repo':repo,'path':rel,'root':str(root),'sha256':hashlib.sha256(data).hexdigest(),'lines':len(data.splitlines())})
    return entries

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',choices=list(PATHS)+['all'])
    p.add_argument('--snapshot',type=Path);p.add_argument('--check',type=Path);a=p.parse_args()
    entries=collect()
    if a.snapshot:a.snapshot.write_text(json.dumps({'scope':'ordered reading anchors; not effective dependency proof or learner completion','entries':entries},ensure_ascii=False,indent=2))
    if a.check:
        expected=json.loads(a.check.read_text())['entries']
        before={(v['repo'],v['path']):v for v in expected}
        failures=[e for e in entries if before.get((e['repo'],e['path']),{}).get('sha256')!=e['sha256']]
        if failures:raise SystemExit('source changed; revisit '+str([(x['repo'],x['path']) for x in failures]))
        print('source hashes match:',len(entries));return
    for e in entries:
        if a.repo in ('all',e['repo']): print(f"{e['root']}/{e['path']}  lines={e['lines']} sha256={e['sha256'][:16]}")
    print('These are reading sources. Check final Cargo.lock/build inputs before claiming edits ship.')
if __name__=='__main__':main()
