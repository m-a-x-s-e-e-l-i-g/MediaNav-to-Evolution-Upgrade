"""Run #111 scenarios against the extracted release, then exercise both prior application sets."""
import contextlib
import io
import json
import sys
from pathlib import Path

from test_md import Migration, verify, REV, KEEP, DBOOT
from build_issue56_repair import ROOT
from verify_installer57 import (NK, ENGINE, RECOVERY, UPDATER, STAGE, CE, VERSION, COMPLETE,
                                PENDING, inputs, norm, sha)
from package_max16 import write


def check(stage, case):
    assert REV=="MAX61" or int(REV[3:])>=63
    if case == "md":
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            verify(stage)
        checks = [line[5:] for line in captured.getvalue().splitlines() if line.startswith("PASS ")]
        assert len(checks) >= 15
    else:
        source = {"705md": ROOT/"extracted/705md/upgrade",
                  "max57": ROOT/"build/max57-stable-video-01/roundtrip/upgrade",
                  "max64": ROOT/"build/max64-issue10-02/roundtrip/upgrade",
                  "max65": ROOT/"build/max65-issue84-01/roundtrip/upgrade"}[case]
        files = {norm("\\"+p.relative_to(source).as_posix().replace("/","\\")):p.read_bytes()
                 for p in source.rglob("*") if p.is_file()}
        assert files[norm(VERSION)] == (b"7.0.5.MD" if case == "705md" else b"7.0.6."+case.upper().encode())
        files.pop(norm(r"\firmware.hex"), None)
        prior_count = len(files)
        rows, staged, dirs = inputs(stage)
        for key in list(files):
            parent = key.rsplit("\\",1)[0]
            while parent:
                dirs.add(parent)
                parent = parent.rsplit("\\",1)[0]
        for key, data in staged.items():
            if key.startswith(norm(STAGE)+"\\") or key in map(norm,(NK,ENGINE,RECOVERY,UPDATER)) or (
                key.startswith(("\\storage card2\\","\\storage card3\\")) and key != norm(CE)):
                files[key] = data
        auto = int(REV[3:])>=63 and case == "705md"
        if auto:
            from test_restart import Restart, reboot, resume, USED
            files[USED] = b"stale token from a prior completed transaction"
            w = Restart(stage,files,dirs)
            w.processes.append(DBOOT)
            w.behavior = "ignored"
            reboot(w)
            assert w.posts == 1
            w = resume(stage,w)
        else:
            w = Migration(stage,files,dirs)
            w.processes.append(DBOOT)
            w.behavior = "ignored"
            w.skip_answer = 6
            assert w.run(timeout=600) == 0, w.messages
            assert w.posts == w.offers == int(case=="705md")
        assert norm(COMPLETE) in w.files and norm(PENDING) not in w.files and not w.terminated
        assert (KEEP in w.files) == (case=="705md" and not auto)
        assert (("delete",norm(DBOOT)) in w.events) == auto
        for row in rows:
            key = norm("\\"+row["path"].removeprefix("upgrade/").replace("/","\\"))
            if key == norm(r"\firmware.hex"):
                continue
            assert sha(w.files[key]) == sha(files[key] if key==norm(DBOOT) and not auto else staged[norm(STAGE)+key]), key
        checks = [f"{case} application set ({prior_count} files before handoff), active DBoot, "
                  + ("automatic reboot and resume, no touch" if auto else
                     "explicit verified skip" if case=="705md" else "identical DBoot, no prompt")
                  + ", all installed targets checked"]
    write(stage/(case+"-verification.json"), dict(passed=True,cases=len(checks),checks=checks,
          worker_sha256=sha((stage/"roundtrip/upgrade/Storage Card/InstallResume.exe").read_bytes()).hex(),
          physical_tested=False,scope="Packaged MIPS, simulated CE calls and clock, accelerated bulk hashes, after first-stage handoff"))
    print(case, checks, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check(Path(sys.argv[1]).resolve(),sys.argv[2])
