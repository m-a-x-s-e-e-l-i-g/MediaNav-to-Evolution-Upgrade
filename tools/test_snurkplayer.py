"""Offline release selection and failure-mode checks. No GitHub access required."""
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import snurkplayer as s
from installer_next import stable_player as media


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.record = {
            "tag_name": "v1.2.3", "prerelease": False, "draft": False,
            "assets": [{"name": name, "digest": "sha256:" + "a"*64, "state": "uploaded"}
                       for name in (s.BINARY, s.SOURCE)]}

    def resolve(self, tag=None):
        with patch.object(s.subprocess, "check_output", return_value=json.dumps(self.record)) as call:
            result = s.release(tag)
            self.assertTrue(call.call_args.args[0][-1].endswith("tags/"+tag if tag else "/latest"))
            return result

    def test_latest(self):
        self.assertEqual(self.resolve()["version"], "v1.2.3")

    def test_explicit_preview(self):
        self.record.update(prerelease=True, tag_name="v1.2.3-alpha.1")
        with self.assertRaises(ValueError):
            self.resolve()
        self.assertTrue(self.resolve(self.record["tag_name"])["prerelease"])

    def test_draft(self):
        self.record["draft"] = True
        with self.assertRaises(ValueError):
            self.resolve("v1.2.3")

    def test_no_digest(self):
        self.record["assets"][0].pop("digest")
        with self.assertRaises(ValueError):
            self.resolve()

    def test_missing_source(self):
        self.record["assets"].pop()
        with self.assertRaises(ValueError):
            self.resolve()

    def test_offline_corruption_leaves_no_player(self):
        lock = self.root / s.LOCK
        lock.write_text(json.dumps(dict(self.resolve(), player_sha256="b"*64)))
        (self.root / s.BINARY).write_bytes(b"changed")
        (self.root / s.SOURCE).write_bytes(b"source")
        out = self.root / "player"
        with self.assertRaisesRegex(ValueError, "Digest mismatch"):
            s.prepare(out, locked=lock, cache=self.root)
        self.assertFalse(out.exists())

    def test_empty_lock_cannot_fall_back_to_latest(self):
        lock = self.root / s.LOCK
        lock.write_text("{}")
        with patch.object(s, "release") as lookup:
            with self.assertRaisesRegex(ValueError, "Invalid SnurkPlayer lock"):
                s.prepare(self.root / "player", locked=lock)
            lookup.assert_not_called()

    def test_incompatible_interface(self):
        record = self.resolve()
        with zipfile.ZipFile(self.root/s.BINARY, "w") as z:
            z.writestr("manifest.json", json.dumps(dict(version=record["version"],
                       target="wince-mips", launch_api=2)))
        (self.root/s.SOURCE).write_bytes(b"source")
        record["assets"] = {name:s.sha((self.root/name).read_bytes()) for name in (s.BINARY, s.SOURCE)}
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            s.verify(self.root, record)


class MediaBuildTests(unittest.TestCase):
    """Simulate two release tags, replacing only GitHub and the external toolchains."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.latest = None
        self.downloads = []
        self.lookups = 0

    def publish(self, version):
        self.latest = version
        folder = self.root/version
        folder.mkdir()
        exe = bytearray(256)
        exe[:2] = b"MZ"
        struct.pack_into("<I", exe, 60, 64)
        exe[64:70] = b"PE\0\0\x66\x01"
        struct.pack_into("<H", exe, 64+24+68, 9)
        exe.extend(version.encode())
        with zipfile.ZipFile(folder/s.SOURCE, "w") as archive:
            archive.writestr("src/version", version)
            archive.writestr("build/out/old.o", b"stale")
        digest = s.sha(exe)
        manifest = dict(version=version, commit=s.sha(version.encode())[:40], target="wince-mips",
                        launch_api=1, extensions=["avi", "mp4", "mkv"], player_sha256=digest,
                        source_sha256=s.sha((folder/s.SOURCE).read_bytes()))
        with zipfile.ZipFile(folder/s.BINARY, "w") as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("SnurkPlayer.exe", exe)
            archive.writestr("player.json", json.dumps(dict(sha=digest)))
            archive.writestr("decoder-tests.json", json.dumps(dict(sha=digest, touch_exit=True,
                                                                   truncated_rejected=True)))
            archive.writestr("compatibility.json", json.dumps(dict(player=digest, cases=20, passed=True)))
            for name in s.FILES[4:]:
                archive.writestr(name, version)

    def api(self, cmd):
        self.assertEqual(cmd, ["gh", "api", f"repos/{s.REPO}/releases/latest"])
        self.lookups += 1
        assets = [dict(name=name, state="uploaded", digest="sha256:"+s.sha(
            (self.root/self.latest/name).read_bytes())) for name in (s.BINARY, s.SOURCE)]
        return json.dumps(dict(tag_name=self.latest, prerelease=False, draft=False, assets=assets))

    def run_tool(self, cmd, **kwargs):
        self.assertTrue(kwargs["check"])
        if cmd[0] == "gh":
            self.downloads.append(cmd[3])
            for name in (s.BINARY, s.SOURCE):
                shutil.copyfile(self.root/cmd[3]/name, Path(cmd[cmd.index("--dir")+1])/name)
        elif cmd[-1] == "-":
            self.assertFalse((kwargs["cwd"]/"build/out/old.o").exists())
        elif cmd[-1] == "src/build_player.py":
            src = kwargs["cwd"]
            self.assertEqual((src/"src/version").read_text(), json.loads((src.parent/s.LOCK).read_text())["version"])
            shutil.copyfile(src.parent/"SnurkPlayer.exe", src/"build/out/SnurkPlayer.exe")
        else:
            output = cmd[cmd.index("--dll-only")-1]
            source = Path(kwargs["env"]["SNURKPLAYER"])
            data = (source/"src/version").read_bytes()
            if "--vorbis" in cmd:
                data += b" Vorbis"
                (output/"Xiph-LICENSES.txt").write_bytes(b"Xiph")
            (output/"MaxAudio.dll").write_bytes(data)
            (output/"player.json").write_text(json.dumps(dict(sha=s.sha(data))))

    def build(self, name, **options):
        stage = self.root/name
        stage.mkdir()
        with patch.dict(os.environ, SNURKPLAYER="stale"), \
             patch.object(subprocess, "check_output", side_effect=self.api), \
             patch.object(subprocess, "run", side_effect=self.run_tool):
            media.build_media(stage, "zig", **options)
        system = stage/"system"
        system.mkdir()
        (system/"MaxVideo.exe").write_bytes(b"old MAX57 video")
        media.install(stage, system)
        media.verify_bundle(stage, system)
        return stage

    def test_vorbis_build_keeps_player_selection_and_pins_xiph_sources(self):
        from installer_next import vorbis_build
        self.publish("v1.0.0")
        stage = self.build("vorbis", vorbis=True)
        record = media.verify_bundle(stage, stage/"system")
        self.assertEqual(record["version"], "v1.0.0")
        self.assertEqual(record["audio_sha256"], s.sha(b"v1.0.0 Vorbis"))
        self.assertEqual(record["vorbis_licenses_sha256"], s.sha(b"Xiph"))
        self.assertEqual(record["vorbis_sources"],
                         {p.name:s.sha(p.read_bytes()) for p in vorbis_build.archives()})
        self.assertEqual(len(record["vorbis_sources"]), 2)

    def test_latest_for_both_and_locked_replay(self):
        self.publish("v1.0.0")
        one = self.build("one")
        self.publish("v1.1.0")
        two = self.build("two")
        repeat = self.build("repeat", locked=one/"snurkplayer"/s.LOCK, cache=one/"snurkplayer")
        self.assertEqual(self.lookups, 2)
        self.assertEqual(self.downloads, ["v1.0.0", "v1.1.0"])
        for name in ("MaxAudio.dll", "MaxVideo.exe"):
            self.assertNotEqual((two/"system"/name).read_bytes(), (one/"system"/name).read_bytes())
            self.assertEqual((repeat/"system"/name).read_bytes(), (one/"system"/name).read_bytes())
        folder = two/"delivery"
        folder.mkdir()
        media.copy_notices(two/"snurkplayer", folder)
        self.assertEqual((folder/"LICENSE").read_text(), "v1.1.0")
        self.assertIn("v1.1.0", (folder/"SnurkPlayer-source.txt").read_text())
        self.assertEqual((two/s.SOURCE).read_bytes(), (self.root/"v1.1.0"/s.SOURCE).read_bytes())

    def test_failure_does_not_fall_back_to_old_files(self):
        with patch.object(subprocess, "check_output", side_effect=subprocess.CalledProcessError(1, "gh")), \
             patch.object(media, "rebuild") as rebuild:
            with self.assertRaisesRegex(ValueError, "latest stable"):
                media.build_media(self.root, "zig")
            rebuild.assert_not_called()
        self.assertFalse((self.root/"snurkplayer").exists())

    def test_reject_mixed_outputs(self):
        self.publish("v1.0.0")
        stage = self.build("test")
        for name in ("MaxAudio.dll", "MaxVideo.exe"):
            target = stage/"system"/name
            data = target.read_bytes()
            target.write_bytes(b"old")
            with self.assertRaisesRegex(ValueError, name):
                media.verify_bundle(stage, target.parent)
            target.write_bytes(data)

    def test_reject_stale_rebuild(self):
        self.publish("v1.0.0")
        original = self.run_tool

        def stale(cmd, **kwargs):
            original(cmd, **kwargs)
            if cmd[-1] == "src/build_player.py":
                (kwargs["cwd"]/"build/out/SnurkPlayer.exe").write_bytes(b"stale")

        with patch.object(self, "run_tool", side_effect=stale):
            with self.assertRaisesRegex(ValueError, "differs from the verified release"):
                self.build("mismatch")
        self.assertFalse((self.root/"mismatch/usb").exists())

    def test_no_unlocked_cache(self):
        with patch.object(s, "release") as lookup:
            with self.assertRaisesRegex(ValueError, "Offline mode needs"):
                media.build_media(self.root, "zig", cache=self.root)
            lookup.assert_not_called()


if __name__ == "__main__":
    unittest.main()
