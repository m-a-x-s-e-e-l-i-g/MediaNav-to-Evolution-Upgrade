"""Build a full private MAX71 issue 116 test package from the published MAX68."""
import argparse
import json
import shutil
import struct
import sys
from pathlib import Path

import pefile
import build_review_update as container
from build_issue56_repair import ROOT
from package_max16 import tree, write
from shortcut import patch, sha

SOURCE = Path(__file__).resolve().parent
INSTALLER = ROOT/'build/issue116-installer-71'
BASE = ROOT/'build/max68-handsfree-02/upgrade.lgu'
PIN = '7340b55dec3cfecd015921ac9b2817a472eb2cb4a1e7d4b20ce688c84960c188'
REV = '7.0.6.MAX71'
CARD = 'upgrade/Storage Card/'
SYS = CARD+'System/'
WRITER, EXTRACT = [ROOT/'tools/vendor/lgu-favremod'/f'{tool}.exe' for tool in ('dir2lgu','lgu2dir')]


def prepare():
    """Reuse the MAX57 transaction protocol with independent MAX71 receipts."""
    INSTALLER.mkdir(exist_ok=True)
    for name in ('installer_resume57.py', 'install_resume57.c', 'recovery57.c',
                 'build_max57.py', 'verify_installer57.py', 'verify_installer57_native.py'):
        text = (SOURCE.parent/'max57'/name).read_text(encoding='utf-8')
        text = text.replace('MAX59','MAX72').replace('MAX58','MAX72').replace('MAX57','MAX71')
        text = text.replace('MXV57','MXV71').replace('mxv57','mxv71')
        if name == 'build_max57.py':
            # Import only the compiler and manifest generator.
            text = text.split('def build(out):')[0]
            text = text.replace('build/max56-video-01','build/max32-iphone-release-01')
        if name == 'verify_installer57.py':
            text = text.replace('MAX56','MAX68').replace('1922-member','1923-member')
        if name == 'verify_installer57_native.py':
            # For releases without local build records use the original updater
            # from the delivery and read its actual startup JAL destination.
            a = text.index("    prev=directory.parent/'max55-video-01'")
            b = text.index('    # Baseline original settings', a)
            text = text[:a] + '''    for version in (42,55,56,57,60,68):
        previous_raw=(directory/'prior'/f'{version}.exe').read_bytes()
        previous_pe=pefile.PE(data=previous_raw,fast_load=True)
        jump=previous_pe.get_dword_at_rva(0x12e4c-0x10000)
        assert jump>>26==3
        f=PreviousNative(previous_raw,next_files)
        assert f.run((jump&0x3ffffff)*4,[])==1 and f.original_called and not f.original_format
        assert f.files[norm(ENGINE)]==b'old MAX43 worker'
        checks.append(f'MAX{version} accepts MAX71 with its original first stage')
''' + text[b:]
        (INSTALLER/name).write_text(text, encoding='utf-8', newline='\n')
    sys.path.insert(0,str(INSTALLER))


def inventory(root):
    return {f.relative_to(root).as_posix():dict(bytes=f.stat().st_size,sha256=sha(f.read_bytes()))
            for f in root.rglob('*') if f.is_file()}


def build(stage):
    assert sha(BASE.read_bytes()) == PIN and sha(EXTRACT.read_bytes()) == container.EXTRACTOR_HASH
    stage.mkdir()
    prepare()
    from build_max57 import compile_c, engine, patch_updater
    payload = stage/'payload'
    container.run_pc_tool(EXTRACT, [BASE,payload], stage/'extract.log')
    before = inventory(payload)
    assert len(before) == 1922 and (payload/SYS/'Version_Info.txt').read_bytes()==b'7.0.6.MAX68'
    write(stage/'before.json',before)
    (stage/'prior').mkdir()
    old = BASE.parent
    for name in ('42.exe','55.exe','56.exe','57.exe','60.exe','AppMain.exe'):
        shutil.copyfile(old/'prior'/name,stage/'prior'/name)
    shutil.copyfile(payload/SYS/'UpgradeManager.exe',stage/'prior/68.exe')
    app, details = patch((payload/SYS/'AppMain.exe').read_bytes())
    (payload/SYS/'AppMain.exe').write_bytes(app)
    write(stage/'shortcut.json',details)
    info = json.loads((old/'AppMain.exe.json').read_bytes())
    assert info['output_sha256']==details['input_sha256']
    info['output_sha256']=sha(app)
    write(stage/'AppMain.exe.json',info)

    desktop,_ = compile_c(stage/'desktop','MaxDesktop.exe',SOURCE/'desktop.c',
        [('COREDLL.dll',0,[555,516,553,286,701,702,247,886,266,858,493,496,1177,95,246,
                            265,875,876,861,870,859,264,260,261,931,935,912,924,923,945,267])])
    (payload/SYS/'MaxDesktop.exe').write_bytes(desktop)
    (payload/SYS/'Version_Info.txt').write_bytes(REV.encode())
    cmn = payload/SYS/'CmnDll.dll'
    old_header = 'MAXmade 7.0.6.MAX68 diagnostics'.encode('utf-16le')
    assert cmn.read_bytes().count(old_header) == 1
    buf = bytearray(cmn.read_bytes().replace(old_header, f'MAXmade {REV} diagnostics'.encode('utf-16le')))
    p = pefile.PE(data=bytes(buf))
    struct.pack_into('<I',buf,p.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum'),p.generate_checksum())
    cmn.write_bytes(buf)
    recovery,_ = compile_c(stage/'menu','Recovery.exe',INSTALLER/'recovery57.c',
                           [('COREDLL.dll',0,[858,493,553,166,165,516,555,556,1231])])
    (payload/CARD/'Recovery.exe').write_bytes(recovery)
    prior = json.loads((ROOT/'build/max30-quieter-logging-development-03/UpgradeManager.exe.json').read_bytes())
    original = (ROOT/'build/max32-iphone-release-01/payload'/SYS/'UpgradeManager.exe').read_bytes()
    assert sha(original) == prior['output_sha256']
    updater, recipe = patch_updater(original,prior)
    for key in ('helper_rows','routines'):
        recipe[key] = prior[key]+recipe[key]
    for key in ('boot_recovery','recovery'):
        recipe[key] = prior[key]
    (stage/'UpgradeManager.exe').write_bytes(updater)
    write(stage/'UpgradeManager.exe.json',recipe)
    (payload/SYS/'UpgradeManager.exe').write_bytes(updater)
    rows = [dict(path=k,after=v) for k,v in sorted(inventory(payload).items()) if k!=CARD+'InstallResume.exe']
    rows.sort(key=lambda r:r['path']==SYS+'dboot.exe')
    assert rows[-1]['path']==SYS+'dboot.exe'
    worker,_ = engine(stage,rows)
    (payload/CARD/'InstallResume.exe').write_bytes(worker)
    after = inventory(payload)
    changed = sorted(k for k in before if before[k]!=after[k])
    assert after.keys()-before.keys()=={SYS+'MaxDesktop.exe'} and set(changed)=={
        CARD+'InstallResume.exe',CARD+'Recovery.exe',SYS+'AppMain.exe',SYS+'CmnDll.dll',
        SYS+'UpgradeManager.exe',SYS+'Version_Info.txt'}
    changed.append(SYS+'MaxDesktop.exe')
    for key in changed:
        if key.endswith('.txt'):
            continue
        p = pefile.PE(str(payload/key))
        assert p.FILE_HEADER.Machine==0x166 and p.OPTIONAL_HEADER.Subsystem==9 and p.verify_checksum(),key
    write(stage/'member-plan.json',dict(changed_members=changed,retained_members=len(after)-len(changed),
          members=[dict(path=k,before=before.get(k),after=after[k]) for k in sorted(after)]))
    print('Ready to test',stage)


def package(stage):
    plan = json.loads((stage/'member-plan.json').read_bytes())
    before = {m['path']:m['before'] for m in plan['members'] if m['before']}
    after = {m['path']:m['after'] for m in plan['members']}
    assert sha(BASE.read_bytes()) == PIN and sha(EXTRACT.read_bytes()) == container.EXTRACTOR_HASH
    assert sha(WRITER.read_bytes()) == container.WRITER_HASH
    tree(stage/'payload',after)
    lgu = stage/'upgrade.lgu'
    assert not lgu.exists()
    container.run_pc_tool(WRITER,['-p','m1',REV,stage/'payload',lgu],stage/'dir2lgu.log')
    container.run_pc_tool(EXTRACT,[lgu,stage/'roundtrip'],stage/'lgu2dir.log')
    tree(stage/'roundtrip',after)
    container.verify_package(BASE,before,'7.0.6.MAX68')
    result = container.verify_package(lgu,after,REV)
    assert len(result.pop('members')) == 1923
    result.update(baseline=PIN,changed_members=plan['changed_members'],retained_members=plan['retained_members'],
                  physical_tested=False,pc_roundtrip=True)
    write(stage/'package-verification.json',result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['prepare','build','package'])
    parser.add_argument('stage',type=Path)
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare()
    else:
        globals()[args.action](args.stage.resolve())
