"""Prepare the next installer from the frozen MAX57 templates, before revision substitution."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "max57"


def has_media(revision):
    # MAX67 isolates the MICOM change on the stable MAX57 application set.
    return revision == "T1" or (int(revision) >= 65 and revision != "67")


def release_revision(value):
    if len(value) != 2 or not value.isascii() or not value.isdecimal() or (
            value not in ("61", "63", "64") and int(value) < 65):
        raise ValueError("Expected 61, 63, 64 or 65 through 99")
    return value


def change(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Unexpected installer template at {before!r}")
    return source.replace(before, after)


def prepare(destination, revision):
    if len(revision) != 2 or not (revision == "T1" or revision.isascii() and revision.isdecimal() and int(revision) >= 61):
        raise ValueError("Use T1 for tests or a fresh revision after MAX60")
    destination.mkdir()
    for name in ("build_max57.py", "installer_resume57.py", "recovery57.c", "install_resume57.c",
                 "verify_installer57.py", "verify_installer57_native.py", "test_issue95.py"):
        text = (BASE/name).read_text(encoding="utf-8")
        if name == "build_max57.py":
            # Use only the compiler and manifest writer, never the old release packager.
            text = text.split("def build(out):")[0]
            text = change(text, "493,161,496]", "493,161,496,286,292,865]")
            text = change(text, "SLEEP, API_COUNT", "SLEEP, FINDWINDOW, WINDOWPID, POSTMSG, API_COUNT")
            if revision != "T1" and int(revision) >= 63:
                text = change(text, "292,865]", "292,865,1582]")
                text = change(text, "POSTMSG, API_COUNT", "POSTMSG, SETPOWER, API_COUNT")
        elif name == "install_resume57.c":
            if revision != "T1" and int(revision) >= 63:
                anchor = "static U retry_dboot("
                text = change(text, anchor, r'''static const W restart_used[]=L"\\Storage Card3\\MAX57-restart.used";
static U restart_dboot(const W *path);
''' + anchor)
                text = change(text, "attempt>=60){remember(path,32);return 0;}", """attempt>=60){
        if(restart_dboot(path))remember(path,32);
        else remember(L"Automatic restart checks failed",23);
        return 0;
    }""")
                anchor = "static U piece("
                text = change(text, anchor, (HERE/"restart.c").read_text(encoding="utf-8") + "\n" + anchor)
                text = change(text, "if(!had_receipt){for(U j=0;", """if(!had_receipt){
        if(!delete_if_present(restart_used))return 0;
        for(U j=0;""")
            # Keep even a bare/unknown/duplicate DBoot busy, but never send it a message.
            text = change(text, "*dboot_busy=1;", """
                *dboot_busy=(!*dboot_busy && is_dboot(p.exe) && p.pid) ? p.pid : NONE;""")
            anchor = "static U replace_dboot("
            text = change(text, anchor, (HERE/"md_close.c").read_text(encoding="utf-8") + anchor)
            text = change(text, "if(!busy&&!rechecked){", """/* Allow five seconds for natural exit. Ask once, with a verified candidate. */
        if(attempt==20 && busy && !request_md_close(r->path,busy))return 0;
        if(!busy&&!rechecked){""")
            text = change(text, "if(!retry_dboot(start,attempt,r->path))return 0;",
                          """if(!retry_dboot(start,attempt,r->path))
            return failed_error==32 && is_dboot(failed_path) && offer_skip(r->path);""")
            text = change(text, "if(!replace_dboot(r))return 0;", """if(!replace_dboot(r))return 0;
        if(keep_md)return advance_kept_md(r);""")
            text = change(text, "phase=cursor.pass?3:2;", """phase=cursor.pass?3:2;
        if(keep_md && is_dboot(r->path)){
            if(!advance_kept_md(r))return 0;
            continue;
        }
        """)
            text = change(text, "if(!protect_boot()||!receipt()", "if(!protect_boot()||!load_md_choice()||!receipt()")
            text = change(text, "if(completed_resume)goto committed;", """if(completed_resume){
        if(keep_md && !known_md(md_path))return 0;
        goto committed;
    }""")
            text = change(text, "if(!repair_files())return 0;", """if(!repair_files())return 0;
    /* A restart can load a pass-2 journal without running the verification loop. */
    if(keep_md && (!md_receipt(0)||!known_md(md_path)))return 0;""")
            text = change(text, 'L"all application blocks verified"',
                          'keep_md?L"applications verified with retained MD DBoot":L"all application blocks verified"')
            text = change(text, 'L"MAX57 application install finished, verified, normal startup enabled"',
                          'keep_md?L"MAX57 finished with 7.0.5 MD DBoot retained":L"MAX57 application install finished, verified, normal startup enabled"')
            text = change(text, 'append(status,saved);append(status,L"', r'''append(status,saved);
        if((phase==2||phase==3)&&e==32&&is_dboot(saved))
            append(status,L"\r\nDBoot is busy. Progress saved. Keep USB connected.\r\nA full startup can resume the update. Do not cut power.\r\nNO in Recovery opens Windows CE.");
        else append(status,L"''')
        elif name == "recovery57.c":
            text = change(text, "static U desktop(void){", r'''static U desktop(U staged){
    /* Old MD accepts CreateProcess but forwards the recovery argument to the updater. */
    if(staged||kept_md())return launch(L"\\Windows\\explorer.exe",0);
    ''')
            text = change(text, "static U desktop(U staged){", r'''static U kept_md(void){
    return API(3,U(*)(const W*))(L"\\Storage Card3\\MAX57-keep-md.bin")!=0xffffffffu;
}
static U desktop(U staged){''')
            text = change(text, "Windows CE will open through DBoot now.", "Windows CE will open now.")
            text = change(text, "if(!lock){desktop();", "if(!lock){desktop(1);")
            text = change(text, "if(desktop())", "if(desktop(staged))")
            text = change(text, "Repair verifies files and does not replay settings formatting.",
                          "Repair continues this update. It cannot restore the old version.")
        elif name == "verify_installer57_native.py":
            db = r"(r'\Storage Card\System\dboot.exe','-MAXmadeRecoveryCE')"
            text = change(text, "[2,7],["+db, r"[2,7],[(r'\Windows\explorer.exe','')")
            text = change(text, "Resume'),"+db+",", "Resume'),")
            text = change(text, "native DBoot/ROM desktop fallback", "direct ROM desktop fallback")
        if name == 'test_issue95.py':
            # Reuse the clock and lock fixture only. Its MAX56 to MAX57 suite belongs to the release.
            text = text.split('def verify(stage):')[0]
        text = text.replace("MAX57", "MAX"+revision).replace("MXV57", "MXV"+revision).replace("mxv57", "mxv"+revision.lower())
        if name == "verify_installer57.py":
            text = text.replace("MAX56", "MAX57")
            if has_media(revision):
                text = change(text,"1922-member","1923-member")
        if name == "verify_installer57_native.py":
            before = "    # Baseline original settings"
            text = change(text, before, """    prev=directory.parent/'max57-stable-video-01'
    meta=json.loads((prev/'UpgradeManager.exe.json').read_bytes())
    f=PreviousNative((prev/'roundtrip/upgrade/Storage Card/System/UpgradeManager.exe').read_bytes(),next_files)
    assert f.run(meta['resume57']['startup'],[])==1 and f.original_called and not f.original_format
    assert f.files[norm(ENGINE)]==b'old MAX43 worker'
    checks.append('MAX57 accepts the next release using its original first stage')
""" + before)
        (destination/name).write_text(text, encoding="utf-8", newline="\n")
