"""Assemble the MAX57 release only after verification."""
from pathlib import Path
import hashlib,shutil,json,zipfile,sys
D=Path(__file__).resolve().parent
stage=Path(sys.argv[1]).resolve()
destination=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else D.parent/'max57-stable-delivery'
out=destination/'maxmade-7.0.6.MAX57'
zip_path=out.parent/(out.name+'.zip')
def sha(data):return hashlib.sha256(data).hexdigest()
reports={k:json.loads((stage/(k+'-verification.json')).read_bytes()) for k in ['package','source','theme','usb','media','moon','packs','controls','corners','night','worker','native','scope','v3','issue95','avrcp','video']}
pkg=reports.pop('package')
assert pkg['revision']=='7.0.6.MAX57' and pkg['passed'] and pkg['native_extraction_verified']
assert pkg['exact_previous_members']==1916 and pkg['members']==1922
assert not pkg['added_members'] and 'upgrade/Storage Card/System/MaxVideo.exe' in pkg['changed_members']
assert all(v['passed'] and v['cases']>0 for v in reports.values())
assert reports['moon']['cases']>=20 and reports['v3']['cases']>=76
assert any('Minimal reconnect' in check for check in reports['v3']['checks'])
assert sha((stage/'upgrade.lgu').read_bytes())==pkg['lgu_sha256']
assert pkg['appmain_sha256']==reports['theme']['output_sha256']==reports['source']['output_sha256']
assert pkg['appmain_sha256']==reports['scope']['appmain_sha256']==reports['night']['appmain_sha256']==reports['v3']['appmain_sha256']==reports['corners']['appmain_sha256']
system=stage/'roundtrip/upgrade/Storage Card/System'
assert reports['scope']['source']=='roundtrip'
assert sha((system/'AppMain.exe').read_bytes())==pkg['appmain_sha256']
assert sha((system/'Blue.exe').read_bytes())==reports['media']['blue_sha256']
assert sha((system/'MgrUSB.exe').read_bytes())==reports['scope']['usb_sha256']==reports['usb']['output_sha256']
from shuffle_scope import CONFIG,LABELS
base = D.parent/'max56-video-01/payload/upgrade/Storage Card/System'
for name in ['Blue.exe','MgrUSB.exe','dboot.exe']:
    assert (base/name).read_bytes() == (system/name).read_bytes()
video=reports['video']
assert video['appmain_sha256']==pkg['appmain_sha256']
assert video['player_sha256']==sha((system/'MaxVideo.exe').read_bytes())
samples=stage/'MAX57-USB-video-tests.zip'
assert video['sample_zip_sha256']==sha(samples.read_bytes())
from snurkplayer import LOCK, BINARY, SOURCE, verify
bundle=D.parent/'issue92/max57-stable/snurkplayer'
lock=json.loads((stage/LOCK).read_bytes())
checked,files=verify(bundle,lock)
assert not lock["prerelease"] and "-" not in lock["version"]
assert checked==lock and files['SnurkPlayer.exe']==(system/'MaxVideo.exe').read_bytes()
pkg['snurkplayer']=lock
compat=json.loads(files['compatibility.json'])
assert compat['passed'] and compat['player']==video['player_sha256']
assert {'milliseconds','bytes','queued','counter_beyond_buffer','late_display','stalled_counter'} <= {
    r.get('scenario') for r in compat['results']}
reports['compatibility']=compat
played=[]
for group in ('extended','display','hd'):
    report=json.loads((stage/(group+'-verification.json')).read_bytes())
    assert report['passed'] and report['cases']==len(report['results'])
    played.extend(report['results'])
assert sorted((r['file'],r['frames']) for r in played)==sorted((r['file'],r['frames']) for r in video['samples'])
assert all(abs(r['simulated_ms']-8000)<=6 for r in played)
reports['playback']=dict(passed=True,cases=len(played),results=sorted(played,key=lambda r:r['file']))
pkg.update(video=video,compatibility=compat,playback=reports['playback'],prerelease=False)
assert reports['avrcp']['blue_sha256']==sha((system/'Blue.exe').read_bytes())
assert reports['issue95']['cases']>=17
assert reports['issue95']['worker_sha256']==sha((system.parent/'InstallResume.exe').read_bytes())
assert (D/'install_resume57.c').read_bytes()==(stage/'engine/install_resume57.c').read_bytes()
assert (D/'recovery57.c').read_bytes()==(stage/'menu/recovery57.c').read_bytes()
for name in ['AppMain.exe','MgrUSB.exe']:
 data=(system/name).read_bytes()
 for caption in [CONFIG]+(LABELS if name=='AppMain.exe' else []):
    assert (caption+'\0').encode('utf-16le') in data
pkg.update(checks={k:v['cases'] for k,v in reports.items()},blue_sha256=reports['media']['blue_sha256'],
           usb_sha256=reports['scope']['usb_sha256'],revision_note='MAX57 includes USB video. Bundles SnurkPlayer '+lock['version']+' from its standalone release.',
           limitations='Offline MIPS execution with simulated APIs. No motion interlock. Hardware playback, audio routing, camera priority and installation remain unverified.')
pkg['total_checks']=sum(pkg['checks'].values())
assert not zip_path.exists()
out.mkdir(parents=True,exist_ok=False)
plan=(D/'TEST-PLAN.md').read_text(encoding='utf-8')
(out/'TEST-PLAN.md').write_text(plan.replace('launches SnurkPlayer from','launches SnurkPlayer '+lock['version']+' from'),encoding='utf-8')
shutil.copyfile(stage/'upgrade.lgu',out/'upgrade.lgu')
(out/'VERIFICATION.json').write_text(json.dumps(pkg,indent=2)+'\n')
shutil.copyfile(stage/LOCK,out/LOCK)
names=['upgrade.lgu','TEST-PLAN.md','VERIFICATION.json',LOCK]
(out/'SnurkPlayer-source.txt').write_text(
    f"SnurkPlayer {lock['version']} (GPL-3.0)\n"
    f"https://github.com/{lock['repository']}/releases/download/{lock['version']}/{SOURCE}\n"
    f"SHA-256 {lock['assets'][SOURCE]}\n", encoding="ascii")
names.append('SnurkPlayer-source.txt')
for name in ['THIRD-PARTY.txt','LICENSE','FFmpeg-LICENSE','musl-COPYRIGHT','Zig-LICENSE']:
 (out/name).write_bytes(files[name])
 names.append(name)
(out/'SHA256SUMS.txt').write_text(''.join(f'{sha((out/name).read_bytes())}  {name}\n' for name in names),encoding='ascii')
names.append('SHA256SUMS.txt')
with zipfile.ZipFile(zip_path,'x',zipfile.ZIP_DEFLATED) as z:
 for name in names:z.write(out/name,name)
with zipfile.ZipFile(zip_path) as z:
 assert z.namelist()==names and z.testzip() is None
 for name in names:assert z.read(name)==(out/name).read_bytes()
 for line in z.read('SHA256SUMS.txt').decode('ascii').splitlines():
  value,name=line.split('  ')
  assert sha(z.read(name))==value
print(zip_path,zip_path.stat().st_size,sha(zip_path.read_bytes()))
print(pkg['total_checks'],pkg['lgu_sha256'])
shutil.copyfile(samples,destination/samples.name)
assert sha((destination/samples.name).read_bytes())==video['sample_zip_sha256']
sources=destination/'MAX57-video-sources.zip'
with zipfile.ZipFile(sources,'x',zipfile.ZIP_DEFLATED) as z:
 for f in sorted(D.iterdir()):
  if f.is_file() and f.suffix in {'.h','.c','.py','.ps1','.md'} and not f.name.endswith('.link.c'):
   z.write(f,f.name)
 z.write(stage/LOCK,LOCK)
with zipfile.ZipFile(sources) as z:
 assert not z.testzip()
 assert json.loads(z.read(LOCK))==lock
 assert sha(z.read('install_resume57.c'))==json.loads((stage/'engine/build.json').read_bytes())['source_sha256']
for name in (BINARY,SOURCE):
 shutil.copyfile(bundle/name,destination/name)
 assert sha((destination/name).read_bytes())==lock['assets'][name]
print(sources,sha(sources.read_bytes()))
