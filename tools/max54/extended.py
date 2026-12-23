"""Play the supplied USB files through end of stream with a simulated CE clock."""
import json,sys,zipfile
from pathlib import Path
from video54 import playback,sha

stage=Path(sys.argv[1]).resolve()
video=json.loads((stage/'video-verification.json').read_bytes())
rows=[]
groups={'extended':('01','02','05','06','07','08'),'display':('03','04'),'hd':('09',)}
group=sys.argv[2] if len(sys.argv)>2 else 'extended'
selected=groups[group]
if group=='extended' and any(item['file']=='10 Tracks.mkv' for item in video['samples']):
    selected+=('10',)
with zipfile.ZipFile(stage/'MAX54-USB-video-tests.zip') as archive:
    for item in video['samples']:
        name=item['file']
        if name[:2] not in selected:continue
        data=archive.read('Video/'+name)
        assert sha(data)==item['sha']
        hz=24000 if name.startswith('08') else 44100
        n,pcm,ms=playback(data,0,bundled=True,extension=Path(name).suffix[1:],long_clip=True,
                          clock='queued')
        assert n==item['frames'] and abs(ms-8000)<=6,(name,n,ms)
        if item['pcm_bytes']:assert abs(pcm//4-hz*8)<1152,(name,pcm)
        else:assert not pcm
        rows.append(dict(file=name,frames=n,pcm_bytes=pcm,simulated_ms=ms))
        print(rows[-1],flush=True)
assert len(rows)==len(selected)
(stage/f'{group}-verification.json').write_text(json.dumps(dict(passed=True,cases=len(rows),results=rows),indent=2))
