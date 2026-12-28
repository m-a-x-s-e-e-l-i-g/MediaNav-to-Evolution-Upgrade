"""Create the prerelease ZIP from the verified full image and the MAX57 player notices."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path

from max61 import SYS, sha
PIN = "f40cf03907fa748fc885599cb8c9547f0c025e89afce30ae3fc27f60781dc668"


def deliver(stage, out, prior, revision="61"):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    assert revision in ("61","63","64","65")
    version = "7.0.6.MAX"+revision
    source = Path(__file__).resolve().parents[2]/"releases"/version
    scenarios = ("md","705md","max57") + (("restart",) if revision in ("63","64","65") else ())
    if revision=="65":
        scenarios += ("max64",)
    suites = ("worker","native",*scenarios) + (("audio",) if revision in ("64","65") else ())
    if revision=="65":
        suites += ("usb",)
    reports = {key:json.loads((stage/f"{key}-verification.json").read_bytes()) for key in (*suites,"package")}
    pkg = reports["package"]
    assert pkg["content"] == version and pkg["baseline"] == PIN
    assert pkg["retained_members"] == {"64":1916,"65":1915}.get(revision,1917)
    if revision in ("64","65"):
        assert reports["audio"]["micom_sha256"] == sha((stage/"roundtrip"/SYS/"MicomManager.exe").read_bytes())
    assert pkg["header_crc_valid"] and pkg["member_crc_sizes_hashes_valid"] and pkg["pc_roundtrip"]
    assert pkg["independent_cipher_headers"] == 1922+(revision=="65")
    if revision=="65":
        for name in ("MgrUSB.exe","MaxAudio.dll"):
            assert reports["usb"]["hashes"][name]==sha((stage/"roundtrip"/SYS/name).read_bytes())
    assert sha((stage/"upgrade.lgu").read_bytes()) == pkg["lgu_sha256"]
    assert all(reports[key]["passed"] and reports[key]["cases"] == len(reports[key]["checks"]) for key in suites)
    worker = sha((stage/"roundtrip/upgrade/Storage Card/InstallResume.exe").read_bytes())
    assert all(reports[key]["worker_sha256"] == worker for key in scenarios)
    assert sha((prior/"upgrade.lgu").read_bytes()) == PIN
    print("Passing cases",sum(reports[key]["cases"] for key in suites))
    lock = json.loads((prior/'snurkplayer.lock.json').read_bytes())
    assert sha((stage/'roundtrip'/SYS/'MaxVideo.exe').read_bytes())==lock['player_sha256']
    assert sha((prior.parent/'SnurkPlayer-source.zip').read_bytes())==lock['source_sha256']
    out.mkdir()
    folder = out/f'maxmade-{version}'
    folder.mkdir()
    for name in ('LICENSE','musl-COPYRIGHT','Zig-LICENSE','FFmpeg-LICENSE','THIRD-PARTY.txt',
                 'SnurkPlayer-source.txt','snurkplayer.lock.json'):
        shutil.copyfile(prior/name,folder/name)
    shutil.copyfile(prior.parent/'SnurkPlayer-source.zip',out/'SnurkPlayer-source.zip')
    shutil.copyfile(stage/'upgrade.lgu',folder/'upgrade.lgu')
    shutil.copyfile(source/'TEST-PLAN.md',folder/'TEST-PLAN.md')
    if revision=="65":
        with zipfile.ZipFile(out/"MaxAudio-source.zip","x",zipfile.ZIP_DEFLATED) as z:
            for name in ("audio65.py","usb65.c","packets65.h","tags65.h","transport65.h","test_usb65.py"):
                z.write(Path(__file__).parent/name,name)
            for name in ("LICENSE","snurkplayer.lock.json","THIRD-PARTY.txt","TEST-PLAN.md"):
                z.write(folder/name,name)
            z.write(out/"SnurkPlayer-source.zip","SnurkPlayer-source.zip")
        with zipfile.ZipFile(out/"MaxAudio-source.zip") as z:
            assert z.testzip() is None
    (folder/'VERIFICATION.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
    sums = ''.join(f'{sha(f.read_bytes())}  {f.name}\n' for f in sorted(folder.iterdir()))
    (folder/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    archive = out/(folder.name+'.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(folder.iterdir()):
            z.write(path,path.name)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert sha(z.read('upgrade.lgu'))==pkg['lgu_sha256']
    sums = ''.join(f'{sha(f.read_bytes())}  {f.name}\n' for f in (folder/'upgrade.lgu',archive,out/'SnurkPlayer-source.zip'))
    if revision=="65":
        sums += f'{sha((out/"MaxAudio-source.zip").read_bytes())}  MaxAudio-source.zip\n'
    (out/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    print(archive,sums)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('prior',type=Path)
    parser.add_argument('revision',nargs='?',choices=('61','63','64','65'),default='61')
    args = parser.parse_args()
    deliver(args.stage,args.out,args.prior,args.revision)
