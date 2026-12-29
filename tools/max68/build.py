"""Build a full MAX68 issue 86 test package from the published MAX60."""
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
from handsfree import patch, sha

SOURCE = Path(__file__).resolve().parent
INSTALLER = ROOT/'build/issue86-installer'
BASE = ROOT/'build/max60-reconnect-01/upgrade.lgu'
PIN = '7495bf98eb705fa4b3d32ed455ed40ae4c68d11c76fb08ff7ae93dc38f79de6b'
REV = '7.0.6.MAX68'
CARD = 'upgrade/Storage Card/'
SYS = CARD+'System/'
WRITER, EXTRACT = [ROOT/'tools/vendor/lgu-favremod'/f'{tool}.exe' for tool in ('dir2lgu','lgu2dir')]


def prepare():
    """Reuse the MAX57 transaction protocol with independent MAX68 receipts."""
    INSTALLER.mkdir(exist_ok=True)
    for name in ('installer_resume57.py', 'install_resume57.c', 'recovery57.c',
                 'build_max57.py', 'verify_installer57.py', 'verify_installer57_native.py'):
        text = (SOURCE.parent/'max57'/name).read_text(encoding='utf-8')
        text = text.replace('MAX59','MAX69').replace('MAX58','MAX69').replace('MAX57','MAX68')
        text = text.replace('MXV57','MXV68').replace('mxv57','mxv68')
        if name == 'build_max57.py':
            # Import only the compiler and manifest generator.
            text = text.split('def build(out):')[0]
            text = text.replace('build/max56-video-01','build/max32-iphone-release-01')
        if name == 'verify_installer57.py':
            text = text.replace('MAX56','MAX60')
        if name == 'verify_installer57_native.py':
            # For releases without local build records use the original updater
            # from the delivery and read its actual startup JAL destination.
            a = text.index("    prev=directory.parent/'max55-video-01'")
            b = text.index('    # Baseline original settings', a)
            text = text[:a] + '''    for version in (42,55,56,57,60):
        previous_raw=(directory/'prior'/f'{version}.exe').read_bytes()
        previous_pe=pefile.PE(data=previous_raw,fast_load=True)
        jump=previous_pe.get_dword_at_rva(0x12e4c-0x10000)
        assert jump>>26==3
        f=PreviousNative(previous_raw,next_files)
        assert f.run((jump&0x3ffffff)*4,[])==1 and f.original_called and not f.original_format
        assert f.files[norm(ENGINE)]==b'old MAX43 worker'
        checks.append(f'MAX{version} accepts MAX68 with its original first stage')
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
    assert len(before) == 1922 and (payload/SYS/'Version_Info.txt').read_bytes()==b'7.0.6.MAX60'
    write(stage/'before.json',before)
    (stage/'prior').mkdir()
    shutil.copyfile(payload/SYS/'UpgradeManager.exe',stage/'prior/60.exe')
    shutil.copyfile(payload/SYS/'AppMain.exe',stage/'prior/AppMain.exe')
    shutil.copyfile(ROOT/'build/max42-issue78-candidate-02/roundtrip'/SYS/'UpgradeManager.exe',stage/'prior/42.exe')
    shutil.copyfile(ROOT/'build/max60-reconnect-01/prior/57.exe',stage/'prior/57.exe')
    for v in (55,56):
        folder = stage/'prior'/str(v)
        lgu = ROOT/f'build/max{v}-delivery/maxmade-7.0.6.MAX{v}/upgrade.lgu'
        container.run_pc_tool(EXTRACT,[lgu,folder],stage/f'extract{v}.log')
        assert (folder/SYS/'Version_Info.txt').read_bytes() == f'7.0.6.MAX{v}'.encode()
        shutil.copyfile(folder/SYS/'UpgradeManager.exe',stage/f'prior/{v}.exe')
    app, details = patch((payload/SYS/'AppMain.exe').read_bytes())
    (payload/SYS/'AppMain.exe').write_bytes(app)
    write(stage/'handsfree.json',details)
    # Carry forward the tested addresses for the MAX42 startup regression suite.
    old = ROOT/'build/max54-video-01'
    source = json.loads((old/'AppMain.exe.json').read_bytes())
    original = (old/'payload'/SYS/'AppMain.exe').read_bytes()
    assert source['output_sha256']==sha(original)
    a,b = [pefile.PE(data=z,fast_load=True) for z in (original,app)]
    for address in list(source['hooks'].values())+[v for v in source['settings'].values() if type(v)==int]:
        assert a.get_data(address-65536,0x400)==b.get_data(address-65536,0x400)
    info = {k:source[k] for k in ('hooks','settings','apis')}
    info['output_sha256'] = sha(app)
    write(stage/'AppMain.exe.json',info)
    (payload/SYS/'Version_Info.txt').write_bytes(REV.encode())
    cmn = payload/SYS/'CmnDll.dll'
    old_header = 'MAXmade 7.0.6.MAX60 diagnostics'.encode('utf-16le')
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
    assert before.keys()==after.keys() and set(changed)=={
        CARD+'InstallResume.exe',CARD+'Recovery.exe',SYS+'AppMain.exe',SYS+'CmnDll.dll',
        SYS+'UpgradeManager.exe',SYS+'Version_Info.txt'}
    for key in changed:
        if key.endswith('.txt'):
            continue
        p = pefile.PE(str(payload/key))
        assert p.FILE_HEADER.Machine==0x166 and p.OPTIONAL_HEADER.Subsystem==9 and p.verify_checksum(),key
    write(stage/'member-plan.json',dict(changed_members=changed,retained_members=len(before)-len(changed),
          members=[dict(path=k,before=before[k],after=after[k]) for k in sorted(after)]))
    print('Ready to test',stage)


def package(stage):
    plan = json.loads((stage/'member-plan.json').read_bytes())
    before = {m['path']:m['before'] for m in plan['members']}
    after = {m['path']:m['after'] for m in plan['members']}
    assert sha(BASE.read_bytes()) == PIN and sha(EXTRACT.read_bytes()) == container.EXTRACTOR_HASH
    assert sha(WRITER.read_bytes()) == container.WRITER_HASH
    tree(stage/'payload',after)
    lgu = stage/'upgrade.lgu'
    assert not lgu.exists()
    container.run_pc_tool(WRITER,['-p','m1',REV,stage/'payload',lgu],stage/'dir2lgu.log')
    container.run_pc_tool(EXTRACT,[lgu,stage/'roundtrip'],stage/'lgu2dir.log')
    tree(stage/'roundtrip',after)
    container.verify_package(BASE,before,'7.0.6.MAX60')
    result = container.verify_package(lgu,after,REV)
    assert len(result.pop('members')) == 1922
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
