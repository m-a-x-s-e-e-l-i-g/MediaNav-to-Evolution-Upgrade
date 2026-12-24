"""Verify the extracted MAX57 video pair and create an independent USB test folder."""
import hashlib,json,subprocess,sys,zipfile
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe

root=Path(__file__).resolve().parents[2]
from integration import browser,playback

def sha(b):return hashlib.sha256(b).hexdigest()

def ff(*args):
    return subprocess.check_output([get_ffmpeg_exe(),'-nostdin','-v','error','-xerror','-y',*args])

def verify(stage):
    system=stage/'roundtrip/upgrade/Storage Card/System'
    video=root/'build/issue92'
    app=(system/'AppMain.exe').read_bytes()
    player=(system/'MaxVideo.exe').read_bytes()
    assert app==(video/'max57-stable/AppMain.exe').read_bytes()
    assert player==(video/'max57-stable/snurkplayer/SnurkPlayer.exe').read_bytes()
    assert sha(player)==json.loads((video/'max57-stable/snurkplayer/decoder-tests.json').read_bytes())['sha']
    folder=stage/'samples/Video'
    folder.mkdir(parents=True,exist_ok=True)
    audio='sine=frequency=550:sample_rate=44100:duration=8'
    pulse="volume='if(lt(mod(t,1),0.15),0.35,0)':eval=frame"
    ff('-f','lavfi','-i',audio,'-af',pulse,'-c:a','libmp3lame','-b:a','96k',str(folder/'00 Audio.mp3'))
    cases=[]
    for label,size,sound,profile in [
        ('01 Silent','320x192',None,'baseline'),('02 Sound','400x240','aac','baseline'),
        ('03 Full','800x480','aac','high'),('04 JPEG','320x192',None,'mjpeg'),
        ('05 MP3','400x240','libmp3lame','baseline'),('06 Xvid','400x240',None,'mpeg4'),
        ('07 MPEG2 FLAC','320x192','flac','mpeg2video'),('08 AAC 24k','400x240','aac','baseline'),
        ('09 HD','1280x720','aac','high')]:
        target=folder/(label+('.avi' if profile in ('mpeg4','mjpeg') else '.mp4'))
        rate=25 if profile=='mpeg2video' else 12
        args=['-f','lavfi','-i',f'testsrc2=size={size}:rate={rate}:duration=8']
        if sound:
            args+=['-f','lavfi','-i',audio,'-af',pulse,'-c:a',sound,'-ac','2']
            if sound!='flac':args+=['-b:a','96k']
            if label.startswith('08'):args+=['-ar','24000']
        args+=['-vf',"drawbox=x=0:y=0:w=iw:h=16:color=white:t=fill:enable='lt(mod(t,1),0.15)'",
               '-threads:v','1']
        if profile in ('baseline','high'):
            args+=['-c:v','libx264','-pix_fmt','yuv420p','-profile:v',profile,
                   '-bf','0','-g','12','-refs','1','-crf','25','-movflags','+faststart']
            if label.startswith('05'):args+=['-video_track_timescale','90000']
        elif profile=='mjpeg':args+=['-c:v','mjpeg','-q:v','5','-pix_fmt','yuvj420p']
        else:
            args+=['-c:v',profile,'-bf','0','-q:v','5','-pix_fmt','yuv420p']
            args+=['-vtag','XVID'] if profile=='mpeg4' else ['-strict','-2']
        ff(*args,str(target))
        hashes=ff('-i',str(target),'-map','0:v','-f','framehash','-')
        assert sum(1 for line in hashes.splitlines() if not line.startswith(b'#'))==8*rate
        data=target.read_bytes()
        frames,pcm,_=playback(data,0x120000,stop=True,bundled=True,extension=target.suffix[1:])
        assert frames==2 and bool(pcm)==bool(sound)
        cases.append(dict(file=target.name,sha=sha(data),size=size,frames=8*rate,mips_frames_before_touch=frames,pcm_bytes=pcm))
        print(target.name,frames,pcm,flush=True)
    avi=(folder/'04 JPEG.avi').read_bytes()
    sample=(folder/'02 Sound.mp4').read_bytes()
    for delta in [0,0x120000]:
        browser([('Test Clip.avi',avi),('02 Sound.mp4',sample)],delta,second='02 Sound.mp4',out=video/'max57-stable')
    lock=json.loads((video/'max57-stable/snurkplayer/snurkplayer.lock.json').read_bytes())
    mkv='mkv' in lock['extensions']
    if mkv:
        target=folder/'10 Tracks.mkv'
        ff('-f','lavfi','-i','testsrc2=size=160x96:rate=4:duration=8',
           '-f','lavfi','-i',audio,'-f','lavfi','-i','sine=frequency=880:sample_rate=22050:duration=8',
           '-map','0:v','-map','1:a','-map','2:a','-c:v','libx264','-threads:v','1',
           '-profile:v','baseline','-bf','0','-g','4','-c:a','flac','-ac:a:0','2','-filter:a:0',pulse,
           '-metadata:s:a:0','language=nld','-metadata:s:a:1','language=eng',str(target))
        hashes=ff('-i',str(target),'-map','0:v','-f','framehash','-')
        assert sum(1 for line in hashes.splitlines() if not line.startswith(b'#'))==32
        target.with_suffix('.nl.srt').write_bytes(b'1\n00:00:00,000 --> 00:00:07,500\nTik op CC om de taal te veranderen.\n')
        target.with_suffix('.en.srt').write_bytes(b'1\n00:00:00,000 --> 00:00:07,500\nTap CC to change the language.\n')
        data=target.read_bytes()
        for delta in [0,0x120000]:
            browser([('Test Clip.avi',avi),(target.name,data),('Wrong.mkv',sample)],delta,second=target.name,out=video/'max57-stable')
        frames,pcm,_=playback(data,0x120000,stop=True,bundled=True,extension='mkv')
        assert frames==2 and pcm>0
        cases.append(dict(file=target.name,sha=sha(data),size='160x96',frames=32,mips_frames_before_touch=frames,pcm_bytes=pcm))
    with zipfile.ZipFile(stage/'MAX57-USB-video-tests.zip','w',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(folder.iterdir()):z.write(path,'Video/'+path.name)
    with zipfile.ZipFile(stage/'MAX57-USB-video-tests.zip') as z:
        assert z.testzip() is None and len(z.namelist())==(13 if mkv else 10)
        for path in folder.iterdir():assert z.read('Video/'+path.name)==path.read_bytes()
    report=dict(passed=True,cases=len(cases)+2,appmain_sha256=sha(app),player_sha256=sha(player),samples=cases,
                sample_zip_sha256=sha((stage/'MAX57-USB-video-tests.zip').read_bytes()))
    (stage/'video-verification.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':verify(Path(sys.argv[1]).resolve())
