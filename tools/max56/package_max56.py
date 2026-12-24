"""Pack the complete MAX56 test build and compare both extraction paths."""
import argparse
import json
from pathlib import Path

import pefile

import build_review_update as container
from build_max56 import BASE, BASE_SHA, REVISION, ROOT
from package_max16 import tree, write



def package(stage):
    baseline = BASE / 'payload'
    assert container.sha((BASE / 'upgrade.lgu').read_bytes()) == BASE_SHA
    before = {r['path']: r['after'] for r in json.loads((BASE / 'member-plan.json').read_bytes())['members']}
    plan = json.loads((stage / 'member-plan.json').read_bytes())
    after = {r['path']: r['after'] for r in plan['members']}
    system = 'upgrade/Storage Card/System'
    expected_changed = {
        'upgrade/Storage Card/Recovery.exe', 'upgrade/Storage Card/InstallResume.exe',
        *(f'{system}/{name}' for name in (
            'UpgradeManager.exe', 'CmnDll.dll', 'Version_Info.txt', 'MaxVideo.exe', 'AppMain.exe'
        )),
    }
    added=set()
    assert len(after)==1922 and before.keys() | added == after.keys() and not before.keys() & added
    assert {path for path in before if before[path] != after[path]} == expected_changed
    tree(baseline, before)
    tree(stage / 'payload', after)
    original = (baseline / system / 'AppMain.exe').read_bytes()
    candidate = (stage / 'payload' / system / 'AppMain.exe').read_bytes()
    assert container.sha(original)=='162078ec37d262f185df50ec2e24500733326ca47c7dbe7014a3c75c08f49c4a'
    assert container.sha(candidate)=='434cb200694835cba2479caa132b1976e9f5692c6475b508f04035e4a9e48bb4' and candidate==(ROOT/'build/issue92/max56/AppMain.exe').read_bytes()
    assert (stage/'payload'/system/'MaxVideo.exe').read_bytes()==(ROOT/'build/issue92/max56/snurkplayer/SnurkPlayer.exe').read_bytes()
    assert (stage/'payload'/system/'MgrUSB.exe').read_bytes()==(baseline/system/'MgrUSB.exe').read_bytes()
    for path in (expected_changed | added) - {f'{system}/Version_Info.txt'}:
        image = pefile.PE(str(stage / 'payload' / path))
        assert image.FILE_HEADER.Machine == 0x166 and image.OPTIONAL_HEADER.Subsystem == 9
        assert image.verify_checksum(), path
    assert (stage / 'payload' / system / 'Version_Info.txt').read_bytes() == REVISION.encode()
    writer, extractor = (ROOT / 'tools/vendor/lgu-favremod' / name for name in ('dir2lgu.exe', 'lgu2dir.exe'))
    assert container.sha(writer.read_bytes()) == container.WRITER_HASH
    assert container.sha(extractor.read_bytes()) == container.EXTRACTOR_HASH
    lgu = stage / 'upgrade.lgu'
    assert not lgu.exists()
    container.run_pc_tool(writer, ['-p', 'm1', REVISION, stage / 'payload', lgu], stage / 'dir2lgu.log')
    container.run_pc_tool(extractor, [lgu, stage / 'roundtrip'], stage / 'lgu2dir.log')
    tree(stage / 'roundtrip', after)
    key = ROOT / 'sources/MediaNav-usb-seek-timing/src/container/lgu0.json'
    container.xor_key = lambda: bytes.fromhex(json.loads(key.read_bytes())['xor_hex'])
    result = container.verify_package(lgu, after, REVISION)
    assert len(result.pop('members')) == len(after)
    summary = dict(
        passed=True, revision=REVISION, baseline_revision='7.0.6.MAX55',
        baseline_lgu_sha256=BASE_SHA, members=len(after), exact_previous_members=len(before)-len(expected_changed),
        changed_members=sorted(expected_changed), missing_members=[], added_members=sorted(added),
        native_extraction_verified=True, appmain_sha256=container.sha(candidate), car_tested=False, **result
    )
    write(stage / 'package-verification.json', summary)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', type=Path, required=True)
    package(parser.parse_args().stage.resolve())
