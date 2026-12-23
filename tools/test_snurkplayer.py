"""Offline release selection and failure-mode checks. No GitHub access required."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import snurkplayer as s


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


if __name__ == "__main__":
    unittest.main()
