#!/usr/bin/env -S uv run python
"""Register an evidenced visual asset or replay the legacy GLB/Blend import."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from common import ROOT, digest, filehash, writejson

sys.path.insert(0, str(ROOT))
from mechanical_video_next.blender_runtime import run_blender

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path,nargs='?')
    ap.add_argument('--record',type=Path,help='Hash-bound source, rights, scale and object mapping')
    ap.add_argument('--origin',help='Authoritative model URL or owned asset provenance')
    ap.add_argument('--license',help='Declared SPDX identifier for legacy import')
    ap.add_argument('--version')
    args=ap.parse_args()
    legacy = (args.source, args.origin, args.license, args.version)
    if args.record:
        if any(legacy):
            ap.error('--record replaces the legacy source, origin, license and version arguments')
        from mechanical_video_next.asset_import import prepare

        print(json.dumps(prepare(args.record.resolve(strict=True)), ensure_ascii=False))
        return
    if not all(legacy):
        ap.error('Supply --record or the legacy source, --origin, --license and --version')
    source=args.source.resolve(strict=True)
    if args.license.lower() in ['unknown','none','unlicensed','noassertion']:
        ap.error('Unknown license: do not import into production assets')
    if source.suffix.lower() not in ['.blend','.glb']: ap.error('Use self-contained GLB or Blend; pack external glTF buffers first')
    key=digest({'content':filehash(source),'origin':args.origin,'license':args.license,'version':args.version})
    target=ROOT/'assets/assemblies'/key
    receipt=target/'provenance.json'
    if receipt.exists():
        m=json.loads(receipt.read_text())
        if all((target/n).is_file() and filehash(target/n)==h for n,h in m['artifacts'].items()):
            print(json.dumps({'cache_hit':True,'asset':str(target)}))
            return
        raise RuntimeError('Registered asset integrity failure; preserve evidence and re-import to a new version')
    # Validation happens in work first. Failed imports never become approved assets.
    folder=ROOT/'work/imports'/key
    folder.mkdir(parents=True,exist_ok=True)
    run_blender(['--factory-startup','--disable-autoexec','--python-exit-code','1','--python',ROOT/'blender/import_asset.py','--',source,folder/'assembly.blend'],
                log=folder/'import.log', name='import')
    target.mkdir(parents=True,exist_ok=False)
    shutil.copy2(source,target/('source'+source.suffix.lower()))
    for name in ['assembly.blend','assembly.inventory.json']: shutil.copy2(folder/name,target/name)
    writejson(target/'provenance.json',{'source':args.origin,'original_path':str(source),'sha256':filehash(source),'license_declared':args.license,'version':args.version,'scientific_acceptance':False,'artifacts':{n:filehash(target/n) for n in ['assembly.blend','assembly.inventory.json','source'+source.suffix.lower()]}})
    print(target)

if __name__=='__main__': main()
