"""Create the private test ZIP from the verified full image and the MAX57 player notices."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path

from build import PIN, ROOT, SOURCE, SYS, REV, sha


def deliver(stage, out):
    assert not (stage/'REJECTED.txt').exists()
    reports = {name:json.loads((stage/f'{name}-verification.json').read_bytes())
               for name in ('max68','desktop','handsfree','reconnect','source','worker','native','package')}
    pkg = reports['package']
    assert pkg['content']==REV and pkg['baseline']==PIN and pkg['retained_members']==1916
    assert pkg['header_crc_valid'] and pkg['member_crc_sizes_hashes_valid'] and pkg['pc_roundtrip']
    assert pkg['independent_cipher_headers']==1923
    assert all(reports[name]['passed'] for name in ('max68','desktop','handsfree','reconnect','source','worker','native'))
    assert reports['reconnect']['app_sha256']==reports['source']['output_sha256']==sha(
        (stage/'roundtrip'/SYS/'AppMain.exe').read_bytes())
    assert sha((stage/'upgrade.lgu').read_bytes())==pkg['lgu_sha256']
    assert reports['reconnect']['source']==reports['handsfree']['source']=='roundtrip'
    assert reports['desktop']['source']=='roundtrip'
    assert reports['desktop']['app_sha256']==reports['reconnect']['app_sha256']
    assert reports['desktop']['helper_sha256']==sha((stage/'roundtrip'/SYS/'MaxDesktop.exe').read_bytes())
    assert sha((SOURCE/'desktop.c').read_bytes())==json.loads((stage/'desktop/build.json').read_bytes())['source_sha256']
    assert reports['max68']['installed_baseline']=='7.0.6.MAX68'
    assert reports['max68']['verified_old_inputs']==1922
    for name in ('reconnect','desktop','handsfree','source','worker','native'):
        assert reports[name]['cases']==len(reports[name]['checks'])>0
    assert (stage/'roundtrip'/SYS/'Version_Info.txt').read_bytes()==REV.encode()
    assert reports['reconnect']['blue_sha256']==sha((stage/'roundtrip'/SYS/'Blue.exe').read_bytes())
    assert reports['handsfree']['app_sha256']==reports['reconnect']['app_sha256']
    assert reports['handsfree']['blue_sha256']==reports['reconnect']['blue_sha256']
    prior = ROOT/'build/max57-stable-delivery/maxmade-7.0.6.MAX57'
    lock = json.loads((prior/'snurkplayer.lock.json').read_bytes())
    assert sha((stage/'roundtrip'/SYS/'MaxVideo.exe').read_bytes())==lock['player_sha256']
    assert sha((prior.parent/'SnurkPlayer-source.zip').read_bytes())==lock['source_sha256']
    out.mkdir()
    folder = out/f'maxmade-{REV}-issue116'
    folder.mkdir()
    for name in ('LICENSE','musl-COPYRIGHT','Zig-LICENSE','FFmpeg-LICENSE','THIRD-PARTY.txt',
                 'SnurkPlayer-source.txt','snurkplayer.lock.json'):
        shutil.copyfile(prior/name,folder/name)
    shutil.copyfile(prior.parent/'SnurkPlayer-source.zip',out/'SnurkPlayer-source.zip')
    shutil.copyfile(stage/'upgrade.lgu',folder/'upgrade.lgu')
    shutil.copyfile(SOURCE/'TEST-PLAN.md',folder/'TEST-PLAN.md')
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
        for line in z.read('SHA256SUMS.txt').decode('ascii').splitlines():
            digest,name=line.split('  ',1)
            assert sha(z.read(name))==digest
    sums = ''.join(f'{sha(f.read_bytes())}  {f.name}\n' for f in (archive,out/'SnurkPlayer-source.zip'))
    (out/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    print(archive,sums)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage',type=Path)
    parser.add_argument('out',type=Path)
    args = parser.parse_args()
    deliver(args.stage,args.out)
