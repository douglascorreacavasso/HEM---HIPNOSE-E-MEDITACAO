"""Populate candidate files from existing authorized checkouts, without downloading dependencies."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess
D=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--hem-repo',required=True);p.add_argument('--factory-root',required=True);a=p.parse_args();pins=json.loads((D/'SOURCE-PINS.json').read_text());native=D/'native';native.mkdir(exist_ok=True);factories=D/'factories';factories.mkdir(exist_ok=True)
for name,h in pins['native'].items():
 raw=subprocess.check_output(['git','-C',a.hem_repo,'show',pins['native_commit']+':preferencias/'+name]);assert hashlib.sha256(raw).hexdigest()==h;(native/name).write_bytes(raw)
for row in pins['factories']:
 source=Path(a.factory_root)/row['dest'];assert hashlib.file_digest(source.open('rb'),'sha256').hexdigest()==row['sha256'];target=factories/row['dest'];target.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(source,target)
print('Pinned source copied, no neural assets or user data included.')
