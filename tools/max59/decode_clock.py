"""Read MAX59 and MAX62 USB logs. Print clock fields only, never raw log messages."""
from pathlib import Path
import argparse

SETTERS = {1102:'Navigation SetTimeZoneInformation', 1103:'Navigation SetSystemTime',
           1104:'MicomManager SetTimeZoneInformation', 1105:'MicomManager SetSystemTime',
           1106:'MicomManager SetLocalTime'}


def bias(x):
    return f'{x - (1<<32) if x >= 1<<31 else x:+d} min'


def clock(x):
    return f'{x&65535:02d}:{x>>16:02d}'


def describe(event,x,y):
    if event==1099:
        if x:
            if x==3:
                return f'SYS.TXT exceeds {y-1} bytes, diagnostic scan skipped'
            error = {2:'file missing',3:'directory missing',5:'access denied'}.get(y,'error')
            return f"SYS.TXT {('open' if x==1 else 'read')} failed ({error}, CE {y})"
        if y&256:
            return 'SYS.TXT unsupported encoding or embedded NUL'
        device = ['absent','lge_ulc','android','other'][y&3]
        provider = ['inherited','Win32','empty','other'][(y>>2)&3]
        enabled = ['inherited','enabled','disabled','other'][(y>>4)&3]
        warnings = (' [duplicate key]' if y&64 else '')+(' [malformed or long line]' if y&128 else '')
        return f'SYS.TXT device={device}, provider={provider}, sync={enabled}{warnings}'
    if event==1100:
        return 'Navigation lookup ' + {0:'missing',1:'Win32',2:'empty'}.get(x,'other')
    if event==1101:
        return f"Navigation dispatch bias {bias(x)}, {'success' if y else 'failed'}"
    if event in SETTERS:
        value = bias(x) if event in (1102,1104) else clock(x)
        outcome = 'accepted' if not y else 'failed without error code' if y==0xffffffff else f'failed (CE {y})'
        return f'{SETTERS[event]} {value}, {outcome}'
    if event-10 in SETTERS:
        state = {0:'unknown',1:'standard',2:'daylight'}.get(y,'invalid')
        observed = f'base bias {bias(x)}, state={state}' if state!='invalid' else 'zone query failed'
        return f'After {SETTERS[event-10]}, {observed}'
    if event-20 in SETTERS:
        return f'After {SETTERS[event-20]}, UTC {clock(x)}, local {clock(y)}'


def decode(data):
    if data.startswith(b'\xff\xfe') or data[1:2]==b'\0':
        encoding = 'utf-16le'
    else:
        encoding = 'utf-8-sig'
    snapshots = {}
    for line in data.decode(encoding,errors='replace').splitlines():
        fields = line.split('\t',5)
        if len(fields)<5 or fields[1]!='59':
            continue
        try:
            tick,_,event,x,y = (int(v)&0xffffffff for v in fields[:5])
        except ValueError:
            continue
        if 1300<=event<1332:
            snapshots[event-100] = (tick,x,y)
            continue
        prefix = f'{tick:10d} ms'
        if 1200<=event<1232:
            stamp = snapshots.pop(event,None)
            if stamp and (tick-stamp[0])&0xffffffff < 1000:
                prefix = f'{stamp[1]:10d} ms [snapshot #{stamp[2]}]'
            else:
                prefix = 'unknown time [snapshot]'
            event -= 100
        message = describe(event,x,y)
        if message:
            yield f'{prefix}  {message}'


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths',nargs='+',type=Path,help='USB log file or directory')
    args = parser.parse_args()
    count = 0
    for path in args.paths:
        for file in sorted(path.rglob('debug-*.log')) if path.is_dir() else [path]:
            lines = list(decode(file.read_bytes()))
            if lines:
                count += 1
                print(f'--- Log {count} ---')
                print(*lines,sep='\n')
    if not count:
        raise SystemExit('No clock records found. Check Debugging, USB storage and log files.')
