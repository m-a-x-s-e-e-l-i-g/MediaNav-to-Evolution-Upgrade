"""Verify the shipped defaults, the MIPS diagnostic scan and a MAX59 upgrade."""
import json
import sys
from pathlib import Path
from zipfile import ZipFile

from android_clock import ANDROID, DATA, MEDIA_NAV, PIN, patch
from build import PREVIOUS, SYS, CARD, inventory
from decode_clock import describe
from test_diag import Machine, SHARED, stage
from verify_installer57 import Worker, inputs, norm, VERSION


def verify_archive():
    old = PREVIOUS/'roundtrip'
    new = stage/'roundtrip'
    before, after = inventory(old), inventory(new)
    assert len(before) == 1922 and before.keys() == after.keys()
    changes = sorted(k for k in before if before[k] != after[k])
    assert set(changes) == {DATA, CARD+'Recovery.exe', CARD+'InstallResume.exe',
                            SYS+'Version_Info.txt', SYS+'CmnDll.dll', SYS+'UpgradeManager.exe'}
    assert not any(k.lower().endswith('/sys.txt') for k in after)
    assert before[DATA]['sha256'] == PIN
    with ZipFile(old/DATA) as source, ZipFile(new/DATA) as result:
        assert source.namelist() == result.namelist() and len(result.infolist()) == 1921
        assert [n for n in result.namelist() if source.read(n) != result.read(n)] == [ANDROID]
        key = 'IOS_TIME_SYNCHRONIZER="WIN32_OS_TIME_SYNCHRONIZER"'
        assert '[modules]\r\n'+key+'\r\n' in result.read(MEDIA_NAV).decode('utf-16')
        android = result.read(ANDROID).decode('ascii')
        assert '[modules]\r\n'+key+'\r\n' in android and android.count(key) == 1
        assert android.replace(key+'\r\n','').encode() == source.read(ANDROID)
    try:
        patch((new/DATA).read_bytes())
    except ValueError:
        pass
    else:
        raise AssertionError('Applied the patch to an unpinned archive')
    return changes, after[DATA]['sha256']


def scan(sample):
    m = Machine(0)
    m.set(17,SHARED)
    m.write(SHARED+16,1)
    device = b'[device]\r\ntype="android"\r\n'
    for data, expected in [
        (sample, (0,2)),
        (b';'.ljust(3500,b'x')+b'\n'+device, (0,2)),
        (b'[device]\ntype=lge_ulc\n[debug]\nskip_eula=1\n[route]\nhnr_ignored_missing_country_ids=*', (0,1)),
        ('[Device]\n Type = "ANDROID" ; legacy'.encode('utf-16'), (0,2)),
        (device+b'[modules]\nIOS_TIME_SYNCHRONIZER=EMPTY_OS_TIME_SYNCHRONIZER', (0,10)),
        (device+b'[regional.time_timezone_sync]\nenabled=0', (0,34)),
        (device+b'type=lge_ulc', (0,65)),
        (b'[other]\ntype=android', (0,0)),
        (device.ljust(3584), (0,2)),
        (device.ljust(3585), (3,3585)),
    ]:
        m.events.clear()
        m.data = data
        m.call(0x10011e58,2)
        assert m.events == [(1099,*expected)], m.events
        assert not any(m.u.mem_read(0x100cf100,0xf00))
    assert 'device=android, provider=inherited' in describe(1099,0,2)
    for limit in (2048,3584):
        assert f'{limit} bytes, diagnostic scan skipped' in describe(1099,3,limit+1)


def install(sample):
    _, files, dirs = inputs(stage)
    config = norm(r'\Storage Card4\NNG\SYS.TXT')
    data = norm(r'\Storage Card4\NNG\data.zip')
    files[config] = sample
    files[data] = (PREVIOUS/'roundtrip'/DATA).read_bytes()
    worker = Worker(stage,files,dirs)
    assert worker.run(timeout=240) == 0, worker.messages[-1:]
    assert worker.files[norm(VERSION)] == b'7.0.6.MAX62'
    assert worker.files[data] == (stage/'roundtrip'/DATA).read_bytes()
    assert worker.files[config] == sample
    assert not any(config in event for event in worker.events)


if __name__ == '__main__':
    # Keep personal attachments outside the repository. Accept the exact file
    # for a local replay or use a synthetic equivalent of the same size.
    sample = (Path(sys.argv[2]).read_bytes() if len(sys.argv)>2 else
              b'[device]\r\ntype="android"\r\n[android]\r\nfullscreen=1\r\n;'.ljust(2286,b'x'))
    assert len(sample) == 2286
    changes, digest = verify_archive()
    scan(sample)
    install(sample)
    report = dict(passed=True, hardware_tested=False, data_sha256=digest,
                  changed_from_max59=changes, changed_in_data_zip=[ANDROID],
                  checks=['Win32 provider added only to Android modules',
                          'Unrecognized input archive rejected',
                          '10 MIPS SYS.TXT scans including 2286-byte Android profile and overrides',
                          'Simulated installer replaces MAX59 data.zip without accessing SYS.TXT'])
    (stage/'profile-verification.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
