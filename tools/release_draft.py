"""Prepare one verified GitHub draft on main. Publishing remains a manual step."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "TBQ4416/Mizuno-CIT-Seasons"
ORIGINS = {f"https://github.com/{REPO}.git", f"git@github.com:{REPO}.git"}


def _run(*args):
    return subprocess.run(args, cwd=ROOT, stdout=subprocess.PIPE, check=True,
                          encoding="utf-8").stdout.strip()


def _release(tag):
    # A lookup by tag can miss unpublished drafts. Check the authenticated list
    # and let transport or permission failures abort before we push a new tag.
    return _run("gh", "api", "--hostname", "github.com", "--paginate",
                f"repos/{REPO}/releases?per_page=100", "--jq",
                f'.[] | select(.tag_name == "{tag}") | {{draft, html_url, assets}}')


def _remote(ref, commit):
    result = _run("git", "ls-remote", "origin", "refs/heads/main", ref, ref + "^{}")
    refs = {name: sha for sha, name in (line.split() for line in result.splitlines())}
    if refs.get("refs/heads/main") != commit:
        raise ValueError("Local main must match origin/main")
    target = refs.get(ref + "^{}", refs.get(ref))
    if target and target != commit:
        raise ValueError(f"Remote {ref} points to a different commit")
    return target


def create(tag: str, assets: list[Path], notes: Path) -> str:
    """Return the verified draft URL. Never replace a release or move a tag."""
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:-r[1-9][0-9]*)?", tag):
        raise ValueError("Expected a Life version tag")
    if not assets or not notes.is_file() or not notes.stat().st_size:
        raise ValueError("Release assets and notes are required")
    expected = {}
    for path in assets:
        # gh interprets glob characters and treats '#' as a display label.
        if not path.is_absolute() or not path.is_file() or any(c in str(path) for c in "*?[]#"):
            raise ValueError(f"Expected a literal asset path: {path}")
        with path.open("rb") as f:
            expected[path.name] = "sha256:" + hashlib.file_digest(f, "sha256").hexdigest()
    if len({name.casefold() for name in expected}) != len(assets):
        raise ValueError("Release asset names must be unique")

    if _run("git", "branch", "--show-current") != "main" or _run("git", "status", "--porcelain=v1", "-uall"):
        raise ValueError("Create a release from a clean main branch")
    for flags in ((), ("--push",)):
        if _run("git", "remote", "get-url", "--all", *flags, "origin") not in ORIGINS:
            raise ValueError(f"Expected a single origin for {REPO}")
    commit = _run("git", "rev-parse", "--verify", "HEAD")
    ref = "refs/tags/" + tag
    remote = _remote(ref, commit)
    local = _run("git", "tag", "--list", tag)
    if local and _run("git", "rev-parse", "--verify", ref + "^{commit}") != commit:
        raise ValueError(f"Local {ref} points to a different commit")
    if _run("gh", "api", "--hostname", "github.com", f"repos/{REPO}", "--jq", ".permissions.push") != "true":
        raise ValueError("GitHub write access is required to check existing drafts")
    if _release(tag):
        raise ValueError(f"A draft or published release already exists for {tag}")

    title = f"水野生活装饰 {tag}"
    if not remote:
        if not local:
            _run("git", "tag", "-a", tag, "-m", title, commit)
        _run("git", "-c", "push.followTags=false", "push", "origin", f"{ref}:{ref}")
    if not _remote(ref, commit):
        raise ValueError(f"Remote {ref} missing before draft creation")
    _run("gh", "release", "create", tag, "--repo", f"github.com/{REPO}",
         "--verify-tag", "--draft", "--target", commit, "--title", title,
         "--notes-file", str(notes.resolve()), *map(str, assets))
    draft = json.loads(_release(tag) or "{}")
    uploaded = draft.get("assets", [])
    hashes = {a["name"]: a.get("digest") for a in uploaded if a.get("state") == "uploaded"}
    if draft.get("draft") is not True or len(uploaded) != len(expected) or hashes != expected:
        raise ValueError(f"Draft or attachment verification failed for {tag}. Inspect it before publishing.")
    return draft["html_url"]
