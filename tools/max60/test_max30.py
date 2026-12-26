"""Exercise the application transaction with installed MAX30 members after first-stage handoff."""
import sys,json
from pathlib import Path
from verify_installer57 import ROOT, Worker, inputs, norm, sha, STAGE, VERSION, NK, ENGINE, RECOVERY, UPDATER, COMPLETE, PENDING

stage=Path(sys.argv[1]).resolve()
base=ROOT/'build/max30-quieter-logging-development-03'
rows,files,dirs=inputs(stage)
def member(name):
    return norm(chr(92)+name.removeprefix('upgrade/').replace('/',chr(92)))
old=json.loads((base/'member-plan.json').read_bytes())['members']
assert len(old)==1920
for row in rows:
    dest=member(row['path'])
    if dest not in map(norm,[NK,ENGINE,RECOVERY,UPDATER]):
        files.pop(dest,None)
for row in old:
    key=member(row['path'])
    b=(base/'payload'/row['path']).read_bytes()
    assert sha(b).hex()==row['after']['sha256']
    if key not in map(norm,[NK,ENGINE,RECOVERY,UPDATER,r'\firmware.hex']):
        files[key]=b
assert files[norm(VERSION)]==b'7.0.6.MAX30'
f=Worker(stage,files,dirs)
assert f.run(timeout=240)==0,f.messages[-1:]
assert norm(COMPLETE) in f.files and norm(PENDING) not in f.files
for row in rows:
    if row['path']=='upgrade/firmware.hex':continue
    dest=member(row['path'])
    assert sha(f.files[dest]).hex()==row['after']['sha256'],dest
assert f.files[norm(VERSION)]==b'7.0.6.MAX60' and norm(STAGE) not in f.dirs
assert f.files[norm(r'\Storage Card2\private.cfg')]==b'private settings unchanged'
report=dict(passed=True,cases=1,physical_tested=False,installed_baseline='7.0.6.MAX30',verified_old_inputs=len(old),
            installed_application_image_members=len(rows)-1,
            limits='Simulated MAX60 application installation after first-stage handoff. No legacy flash, MCU or physical device test.')
(stage/'max30-verification.json').write_text(json.dumps(report,indent=2))
print(report)
