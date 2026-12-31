"""Replay the MAX68 Bluetooth suites with MAX71 as the final patch step."""
import json
from pathlib import Path
import sys
from build import BASE, SOURCE
from shortcut import sha

stage = Path(sys.argv[1])
prior = json.loads((BASE.parent/'handsfree.json').read_bytes())
new = json.loads((stage/'shortcut.json').read_bytes())
assert prior['output_sha256']==new['input_sha256']
assert new['output_sha256']==sha((stage/'roundtrip/upgrade/Storage Card/System/AppMain.exe').read_bytes())

# Retain the prior suites' byte-for-byte reconstruction assertion and fixtures.
for case in ('test_reconnect.py','test_handsfree.py'):
    path=SOURCE.parent/'max68'/case
    code=path.read_text(encoding='utf-8')
    if case=='test_reconnect.py':
        code=code.replace('raw,extra=patch(orig)', '''raw,extra=patch(orig)
from shortcut import patch as desktop_patch
raw,_=desktop_patch(raw)''')
    else:
        code=code.replace("meta = json.loads((stage/'handsfree.json').read_bytes())",
                          "meta = dict(prior,output_sha256=new['output_sha256'])")
    exec(compile(code,str(path),'exec'),dict(__name__='__main__',__file__=str(path),prior=prior,new=new))
