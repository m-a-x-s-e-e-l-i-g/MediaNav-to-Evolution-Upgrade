"""Create the prerelease ZIP from the verified full image and its matching player notices."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path

from max61 import SYS, sha
from prepare import release_revision, has_media
import stable_player
PIN = "f40cf03907fa748fc885599cb8c9547f0c025e89afce30ae3fc27f60781dc668"


def deliver(stage, out, prior, revision="61"):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    release_revision(revision)
    media = has_media(revision)
    micom = int(revision) >= 64
    version = "7.0.6.MAX"+revision
    source = Path(__file__).resolve().parents[2]/"releases"/version
    scenarios = ("md","705md","max57") + (("restart",) if int(revision) >= 63 else ())
    if media:
        scenarios += ("max64",)
    if media and int(revision)>=66:
        scenarios += ("max65",)
    manager_test = "micom" if revision=="67" else "audio"
    suites = ("worker","native",*scenarios) + ((manager_test,) if micom else ())
    if media:
        suites += ("usb",)
    reports = {key:json.loads((stage/f"{key}-verification.json").read_bytes()) for key in (*suites,"package")}
    pkg = reports["package"]
    assert pkg["content"] == version and pkg["baseline"] == PIN
    video_changed = SYS+"MaxVideo.exe" in pkg["changed_members"]
    assert pkg["retained_members"] == 1917 - micom - media - video_changed
    if micom:
        assert reports[manager_test]["micom_sha256"] == sha((stage/"roundtrip"/SYS/"MicomManager.exe").read_bytes())
    assert pkg["header_crc_valid"] and pkg["member_crc_sizes_hashes_valid"] and pkg["pc_roundtrip"]
    assert pkg["independent_cipher_headers"] == 1922 + media
    if media:
        assert stable_player.verify_bundle(stage, stage/"roundtrip"/SYS) == pkg["media"]
        if int(revision)>=66:
            from vorbis_build import SOURCES, archives
            assert reports["usb"]["vorbis"] and pkg["media"]["vorbis_sources"]==SOURCES
            licenses = stage/"usb/Xiph-LICENSES.txt"
            assert sha(licenses.read_bytes())==pkg["media"]["vorbis_licenses_sha256"]
        for name in ("MgrUSB.exe","MaxAudio.dll"):
            assert reports["usb"]["hashes"][name]==sha((stage/"roundtrip"/SYS/name).read_bytes())
    assert sha((stage/"upgrade.lgu").read_bytes()) == pkg["lgu_sha256"]
    assert all(reports[key]["passed"] and reports[key]["cases"] == len(reports[key]["checks"]) for key in suites)
    worker = sha((stage/"roundtrip/upgrade/Storage Card/InstallResume.exe").read_bytes())
    assert all(reports[key]["worker_sha256"] == worker for key in scenarios)
    print("Passing cases",sum(reports[key]["cases"] for key in suites))
    if not media:
        assert sha((prior/"upgrade.lgu").read_bytes()) == PIN
        lock = json.loads((prior/'snurkplayer.lock.json').read_bytes())
        assert sha((stage/'roundtrip'/SYS/'MaxVideo.exe').read_bytes())==lock['player_sha256']
        assert sha((prior.parent/'SnurkPlayer-source.zip').read_bytes())==lock['source_sha256']
    plan = source/'TEST-PLAN.md'
    if not plan.is_file() and media:
        plan = Path(__file__).with_name("PLAYER-TEST-PLAN.md")
    test_plan = plan.read_text(encoding="utf-8")
    if media:
        test_plan = test_plan.replace("{{FIRMWARE}}", version).replace("{{PLAYER}}", pkg["media"]["version"])
    out.mkdir()
    folder = out/f'maxmade-{version}'
    folder.mkdir()
    if media:
        stable_player.copy_notices(stage/'snurkplayer', folder)
        if int(revision)>=66:
            shutil.copyfile(licenses, folder/licenses.name)
    else:
        for name in ('LICENSE','musl-COPYRIGHT','Zig-LICENSE','FFmpeg-LICENSE','THIRD-PARTY.txt',
                     'SnurkPlayer-source.txt','snurkplayer.lock.json'):
            shutil.copyfile(prior/name,folder/name)
        shutil.copyfile(prior.parent/'SnurkPlayer-source.zip',out/'SnurkPlayer-source.zip')
    shutil.copyfile(stage/'upgrade.lgu',folder/'upgrade.lgu')
    (folder/'TEST-PLAN.md').write_text(test_plan, encoding="utf-8", newline="\n")
    if media:
        with zipfile.ZipFile(out/"MaxAudio-source.zip","x",zipfile.ZIP_DEFLATED) as z:
            for name in ("audio65.py","usb65.c","packets65.h","tags65.h","transport65.h","test_usb65.py"):
                z.write(Path(__file__).parent/name,name)
            for name in ("LICENSE","snurkplayer.lock.json","THIRD-PARTY.txt","TEST-PLAN.md"):
                z.write(folder/name,name)
            z.write(out/"SnurkPlayer-source.zip","SnurkPlayer-source.zip")
            if int(revision)>=66:
                for name in ("vorbis_build.py","vorbis66.c","vorbis_samples.py","vorbis/README.md"):
                    z.write(Path(__file__).parent/name,name)
                for path in archives():
                    z.write(path,"vorbis/"+path.name)
                z.write(licenses,licenses.name)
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
    if media:
        sums += f'{sha((out/"MaxAudio-source.zip").read_bytes())}  MaxAudio-source.zip\n'
    (out/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    print(archive,sums)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('prior',type=Path)
    parser.add_argument('revision',nargs='?',type=release_revision,default='61')
    args = parser.parse_args()
    deliver(args.stage,args.out,args.prior,args.revision)
