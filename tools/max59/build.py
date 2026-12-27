"""Build either clock candidate for issue 80 from the pinned MAX58 image."""
import argparse
import json
import shutil
import sys
from pathlib import Path

import pefile
import build_review_update as container
from build_issue56_repair import ROOT
from package_max16 import tree, write
from debug_image import sha

SOURCE = Path(__file__).resolve().parent
BASE = ROOT/'build/max58-clock-03/upgrade.lgu'
PIN = '90e0980b0a0e23607ec20caac6fb25f12255067f92ab3190be07907949a50a0e'
PREVIOUS = ROOT/'build/max59-clock-01'
PREVIOUS_PIN = 'df5668752212218372fffd292c11b3fdd97a3d285396e4e3319324f1e6d55fe9'
CARD = 'upgrade/Storage Card/'
SYS = CARD+'System/'
WRITER, EXTRACT = [ROOT/'tools/vendor/lgu-favremod'/f'{tool}.exe' for tool in ('dir2lgu','lgu2dir')]


def prepare(revision=59):
    """Reuse the MAX57 transaction protocol with independent receipts."""
    installer = ROOT/f'build/issue80-installer{revision}'
    installer.mkdir(exist_ok=True)
    for name in ('installer_resume57.py', 'install_resume57.c', 'recovery57.c',
                 'build_max57.py', 'verify_installer57.py', 'verify_installer57_native.py'):
        text = (SOURCE.parent/'max57'/name).read_text(encoding='utf-8')
        text = text.replace('MAX58',f'MAX{revision+1}').replace('MAX57',f'MAX{revision}')
        text = text.replace('MXV57',f'MXV{revision}').replace('mxv57',f'mxv{revision}')
        if name == 'build_max57.py':
            # Import only the compiler and manifest generator.
            text = text.split('def build(out):')[0]
            text = text.replace('build/max56-video-01','build/max32-iphone-release-01')
        if name == 'verify_installer57.py':
            text = text.replace('MAX56','MAX59' if revision == 62 else 'MAX58')
        if name == 'verify_installer57_native.py':
            # For releases without local build records use the original updater
            # from the delivery and read its actual startup JAL destination.
            a = text.index("    prev=directory.parent/'max55-video-01'")
            b = text.index('    # Baseline original settings', a)
            versions = (42,55,56,57,58,59) if revision == 62 else (42,55,56,57,58)
            text = text[:a] + f'''    for version in {versions}:
        previous_raw=(directory/'prior'/f'{{version}}.exe').read_bytes()
        previous_pe=pefile.PE(data=previous_raw,fast_load=True)
        jump=previous_pe.get_dword_at_rva(0x12e4c-0x10000)
        assert jump>>26==3
        f=PreviousNative(previous_raw,next_files)
        assert f.run((jump&0x3ffffff)*4,[])==1 and f.original_called and not f.original_format
        assert f.files[norm(ENGINE)]==b'old MAX43 worker'
        checks.append(f'MAX{{version}} accepts MAX{revision} with its original first stage')
''' + text[b:]
        (installer/name).write_text(text, encoding='utf-8', newline='\n')
    sys.path.insert(0,str(installer))
    return installer


def inventory(root):
    return {f.relative_to(root).as_posix():dict(bytes=f.stat().st_size,sha256=sha(f.read_bytes()))
            for f in root.rglob('*') if f.is_file()}


def build(stage, extract_only=False, revision=59):
    assert sha(BASE.read_bytes()) == PIN and sha(EXTRACT.read_bytes()) == container.EXTRACTOR_HASH
    stage.mkdir()
    payload = stage/'payload'
    container.run_pc_tool(EXTRACT, [BASE,payload], stage/'extract.log')
    before = inventory(payload)
    assert len(before) == 1922 and (payload/SYS/'Version_Info.txt').read_bytes()==b'7.0.6.MAX58'
    write(stage/'before.json',before)
    old = BASE.parent
    plan = json.loads((old/'member-plan.json').read_bytes())
    assert before == {m['path']:m['after'] for m in plan['members']}
    (stage/'prior').mkdir()
    for f in (old/'prior').glob('*.exe'):
        shutil.copyfile(f,stage/'prior'/f.name)
    shutil.copyfile(payload/SYS/'UpgradeManager.exe',stage/'prior/58.exe')
    shutil.copyfile(old/'AppMain.exe.json',stage/'AppMain.exe.json')
    if not extract_only:
        finish(stage, revision)


def finish(stage, revision=59):
    from diag import patch_all
    installer = prepare(revision)
    from build_max57 import compile_c, engine, patch_updater
    payload = stage/'payload'
    before = json.loads((stage/'before.json').read_bytes())
    assert inventory(payload)==before
    patch_all(stage,ROOT,installer,revision)
    if revision == 62:
        from android_clock import DATA, patch
        assert sha((PREVIOUS/'upgrade.lgu').read_bytes()) == PREVIOUS_PIN
        updater59 = PREVIOUS/'roundtrip'/SYS/'UpgradeManager.exe'
        assert sha(updater59.read_bytes()) == '61be4fedbc2d40a54eb80a7e9aee695f55cf70733c8f7ad6e2104d6b3413cff6'
        shutil.copyfile(updater59,stage/'prior/59.exe')
        (payload/DATA).write_bytes(patch((payload/DATA).read_bytes()))
    (payload/SYS/'Version_Info.txt').write_bytes(f'7.0.6.MAX{revision}'.encode())
    recovery,_ = compile_c(stage/'menu','Recovery.exe',installer/'recovery57.c',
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
    expected = {
        CARD+'InstallResume.exe',CARD+'Recovery.exe',SYS+'MicomManager.exe',SYS+'CmnDll.dll',
        'upgrade/Storage Card4/NNG/nngnavi.exe',
        SYS+'UpgradeManager.exe',SYS+'Version_Info.txt'}
    if revision == 62:
        expected.add(DATA)
    assert before.keys()==after.keys() and set(changed)==expected
    for key in changed:
        if key.endswith(('.txt','.zip')):
            continue
        p = pefile.PE(str(payload/key))
        assert p.FILE_HEADER.Machine==0x166 and p.OPTIONAL_HEADER.Subsystem==9 and p.verify_checksum(),key
    write(stage/'member-plan.json',dict(changed_members=changed,retained_members=len(before)-len(changed),
          members=[dict(path=k,before=before[k],after=after[k]) for k in sorted(after)]))
    print('Ready to test',stage)


def package(stage, revision=59):
    rev = f'7.0.6.MAX{revision}'
    plan = json.loads((stage/'member-plan.json').read_bytes())
    after = {m['path']:m['after'] for m in plan['members']}
    assert sha(BASE.read_bytes()) == PIN and sha(EXTRACT.read_bytes()) == container.EXTRACTOR_HASH
    assert sha(WRITER.read_bytes()) == container.WRITER_HASH
    tree(stage/'payload',after)
    lgu = stage/'upgrade.lgu'
    assert not lgu.exists()
    assert (stage/'payload'/SYS/'Version_Info.txt').read_bytes() == rev.encode()
    container.run_pc_tool(WRITER,['-p','m1',rev,stage/'payload',lgu],stage/'dir2lgu.log')
    container.run_pc_tool(EXTRACT,[lgu,stage/'roundtrip'],stage/'lgu2dir.log')
    tree(stage/'roundtrip',after)
    result = container.verify_package(lgu,after,rev)
    assert len(result.pop('members')) == 1922
    result.update(baseline=PIN,changed_members=plan['changed_members'],retained_members=plan['retained_members'],
                  physical_tested=False,pc_roundtrip=True)
    write(stage/'package-verification.json',result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['prepare','build','package','extract','finish'])
    parser.add_argument('stage',type=Path)
    parser.add_argument('--revision',type=int,choices=(59,62),default=59)
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(args.revision)
    elif args.action == 'extract':
        build(args.stage.resolve(), True)
    else:
        globals()[args.action](args.stage.resolve(), revision=args.revision)
