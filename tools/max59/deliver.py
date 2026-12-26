"""Create the private test ZIP from the verified full image and the MAX57 player notices."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path

from build import PIN, ROOT, SOURCE, SYS, REV, sha


def deliver(stage, out):
    reports = {name:json.loads((stage/f'{name}-verification.json').read_bytes())
               for name in ('diag','clock','source','worker','native','package')}
    pkg = reports['package']
    assert pkg['content']==REV and pkg['baseline']==PIN and pkg['retained_members']==1915
    assert pkg['header_crc_valid'] and pkg['member_crc_sizes_hashes_valid'] and pkg['pc_roundtrip']
    assert pkg['independent_cipher_headers']==1922
    assert all(reports[name]['passed'] for name in ('diag','clock','source','worker','native'))
    assert reports['clock']['sha256']==reports['source']['output_sha256']==sha(
        (stage/'roundtrip'/SYS/'AppMain.exe').read_bytes())
    assert sha((stage/'upgrade.lgu').read_bytes())==pkg['lgu_sha256']
    for file,digest in reports['diag']['sha256'].items():
        assert sha(next((stage/'roundtrip').rglob(file)).read_bytes())==digest
    prior = ROOT/'build/max57-stable-delivery/maxmade-7.0.6.MAX57'
    lock = json.loads((prior/'snurkplayer.lock.json').read_bytes())
    assert sha((stage/'roundtrip'/SYS/'MaxVideo.exe').read_bytes())==lock['player_sha256']
    assert sha((prior.parent/'SnurkPlayer-source.zip').read_bytes())==lock['source_sha256']
    out.mkdir()
    folder = out/f'maxmade-{REV}-issue80'
    folder.mkdir()
    for name in ('LICENSE','musl-COPYRIGHT','Zig-LICENSE','FFmpeg-LICENSE','THIRD-PARTY.txt',
                 'SnurkPlayer-source.txt','snurkplayer.lock.json'):
        shutil.copyfile(prior/name,folder/name)
    shutil.copyfile(prior.parent/'SnurkPlayer-source.zip',out/'SnurkPlayer-source.zip')
    shutil.copyfile(stage/'upgrade.lgu',folder/'upgrade.lgu')
    shutil.copyfile(SOURCE/'TEST-PLAN.md',folder/'TEST-PLAN.md')
    (folder/'VERIFICATION.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
    shutil.copyfile(SOURCE/'decode_clock.py',folder/'decode_clock.py')
    sums = ''.join(f'{sha(f.read_bytes())}  {f.name}\n' for f in sorted(folder.iterdir()))
    (folder/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    archive = out/(folder.name+'.zip')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(folder.iterdir()):
            z.write(path,path.name)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert sha(z.read('upgrade.lgu'))==pkg['lgu_sha256']
    shutil.copyfile(SOURCE/'decode_clock.py',folder/'decode_clock.py')
    sums = ''.join(f'{sha(f.read_bytes())}  {f.name}\n' for f in (archive,out/'SnurkPlayer-source.zip'))
    (out/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    print(archive,sums)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage',type=Path)
    parser.add_argument('out',type=Path)
    args = parser.parse_args()
    deliver(args.stage,args.out)
