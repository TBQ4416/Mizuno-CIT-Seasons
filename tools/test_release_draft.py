"""Exercise release preparation with every subprocess mocked, including reads."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import release
import release_draft as draft


class CompanionTest(unittest.TestCase):
    spec = {"product": "CIT", "version": "1.4.0", "title": "图鉴", "path": "docs/catalog.html"}
    records = {"CIT": {"version": "1.4.0"}}

    def test_extend_release(self):
        files = {}
        with patch.object(release, "repo_bytes", return_value=b"guide"):
            extras = release.companions([self.spec, dict(self.spec, path="docs/help.txt")],
                                        self.records, files)
        self.assertEqual(files, {"catalog.html": b"guide", "help.txt": b"guide"})
        self.assertEqual(extras[1]["sha256"], hashlib.sha256(b"guide").hexdigest())

    def test_invalid_companions(self):
        for change in ({"version": "0.9.0"}, {"filename": "SHA256SUMS.txt"},
                       {"filename": "MAP.HTML"}, {"filename": "../secret.txt"}, {"sha256": "stale"}):
            with self.subTest(change=change), patch.object(release, "repo_bytes", return_value=b"x"):
                with self.assertRaises(ValueError):
                    release.companions([dict(self.spec, **change)], self.records, {"map.html": b"y"})
        for path in ("../data.txt", "outputs/../data.txt", "dist/release/private.log"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                release.repo_bytes(path)


class DraftTest(unittest.TestCase):
    tag = "v2.9.0-r2"
    ref = "refs/tags/" + tag
    commit = "a" * 40
    other = "b" * 40

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.notes = root / "release.md"
        self.notes.write_text("发行说明", encoding="utf8")
        self.files = [root / n for n in ("Life.mcaddon", "Atlas.html", "Map-SHA256.txt",
                                         "versions.json", "SHA256SUMS.txt")]
        for file in self.files:
            file.write_bytes(file.name.encode())
        self.assets = [{"name": f.name, "state": "uploaded",
                        "digest": "sha256:" + hashlib.sha256(f.read_bytes()).hexdigest()} for f in self.files]
        self.url = "https://github.com/" + draft.REPO + "/releases/tag/untagged-test"
        self.released = False
        self.remote = self.local = None
        self.main = self.commit
        self.overrides = {}
        self.writes = []
        mock = patch.object(draft.subprocess, "run", side_effect=self.run_mock)
        mock.start()
        self.addCleanup(mock.stop)

    def run_mock(self, args, **kwargs):
        self.assertEqual(kwargs["cwd"], draft.ROOT)
        self.assertTrue(kwargs["check"])
        result = self.dispatch(args)
        return subprocess.CompletedProcess(args, 0, stdout=result + "\n")

    def dispatch(self, cmd):
        if cmd in self.overrides:
            return self.overrides[cmd]
        if cmd[:2] == ("git", "branch"):
            return "main"
        if cmd[:2] == ("git", "status"):
            return ""
        if cmd[:2] == ("git", "remote"):
            return f"https://github.com/{draft.REPO}.git"
        if cmd[:2] == ("git", "rev-parse"):
            return self.commit if cmd[-1] == "HEAD" else self.local
        if cmd[:2] == ("git", "ls-remote"):
            refs = f"{self.main}\trefs/heads/main"
            if self.remote:
                refs += f"\n{'c'*40}\t{self.ref}\n{self.remote}\t{self.ref}^{{}}"
            return refs
        if cmd[:3] == ("git", "tag", "--list"):
            return self.tag if self.local else ""
        if cmd[:2] == ("gh", "api"):
            if cmd[-1] == ".permissions.push":
                return "true"
            if not self.released:
                return ""
            return json.dumps({"draft": True, "assets": self.assets, "html_url": self.url})
        self.writes.append(cmd)
        if cmd[:3] == ("git", "tag", "-a"):
            self.local = cmd[-1]
        elif "push" in cmd:
            self.remote = self.local
        elif cmd[:3] == ("gh", "release", "create"):
            self.released = True
        else:
            self.fail(cmd)
        return ""

    def create(self):
        return draft.create(self.tag, self.files, self.notes)

    def test_exact_tag_and_draft(self):
        self.assertEqual(self.create(), self.url)
        tag, push, release = self.writes
        self.assertEqual(tag[:4], ("git", "tag", "-a", self.tag))
        self.assertEqual(tag[-1], self.commit)
        self.assertEqual(push, ("git", "-c", "push.followTags=false", "push", "origin", f"{self.ref}:{self.ref}"))
        self.assertEqual(release[:4], ("gh", "release", "create", self.tag))
        for option in ("--verify-tag", "--draft", "github.com/" + draft.REPO, self.commit, str(self.notes.resolve())):
            self.assertIn(option, release)
        self.assertEqual(release[-len(self.files):], tuple(map(str, self.files)))

    def test_reuse_tags(self):
        self.local = self.commit
        self.create()
        self.assertEqual(len(self.writes), 2)
        self.assertIn("push", self.writes[0])
        self.writes.clear()
        self.local, self.released = None, False
        self.create()
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(self.writes[0][:3], ("gh", "release", "create"))

    def test_conflicts_stop_before_writes(self):
        for attr, value in (("main", self.other), ("local", self.other), ("remote", self.other), ("released", True)):
            with self.subTest(attr=attr), patch.object(self, attr, value), self.assertRaises(ValueError):
                self.create()
        for cmd, result in [
            (("git", "branch", "--show-current"), "develop"),
            (("git", "status", "--porcelain=v1", "-uall"), " M README.md"),
            (("git", "remote", "get-url", "--all", "--push", "origin"), "https://github.com/fork/repo"),
            (("gh", "api", "--hostname", "github.com", f"repos/{draft.REPO}", "--jq", ".permissions.push"), "false"),
        ]:
            self.overrides = {cmd: result}
            with self.subTest(cmd=cmd), self.assertRaises(ValueError):
                self.create()
        self.assertEqual(self.writes, [])

    def test_literal_assets(self):
        bad = self.notes.with_name("versions[1].json")
        bad.write_bytes(b"{}")
        for files in ([], self.files * 2, [bad], [Path("*.mcpack")]):
            with self.assertRaises(ValueError):
                draft.create(self.tag, files, self.notes)
        self.assertEqual(self.writes, [])

    def test_incomplete_or_wrong_assets_leave_draft(self):
        for key, value in (("digest", "sha256:bad"), ("name", "extra.zip"), ("state", "new")):
            self.released = False
            with self.subTest(key=key), patch.dict(self.assets[0], {key: value}), self.assertRaisesRegex(
                    ValueError, "verification failed"):
                self.create()
            self.assertTrue(self.released)


if __name__ == "__main__":
    unittest.main()
