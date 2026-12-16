"""Preview or apply changes from the indexed Blockbench projects to packs/BP and RP.

Run with Python 3.10+ (standard library only). Commit the edited sources, the
derived pack files and tools/model-state.json together. Never edit the state
by hand. The old converter works against its original release in a sandbox.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
STATE = "tools/model-state.json"
BASE = "Mizuno_CIT_1.2.5.mcaddon"
OUTPUT = re.compile(
    r"packs/(?:BP/blocks/[a-z0-9_]+\.json|RP/models/(?:blocks/mzc|entity)"
    r"(?:/[a-z0-9_]+)+\.geo\.json|RP/textures/blocks/mzc/(?:tiles|ctm)/[a-z0-9_]+\.png)"
)


def digest(raw):
    return None if raw is None else hashlib.sha256(raw).hexdigest()


def read(path):
    return path.read_bytes() if path.exists() else None


def inputs(folder):
    """Take a snapshot. A missing source should never trigger a rollback."""
    index = json.loads((folder / "index.json").read_bytes())
    changed = {}
    for group in ("files", "tiles"):
        for rel, entry in index[group].items():
            if not re.fullmatch(r"(?:[\w-]+/)+[\w-]+\.(?:bbmodel|png)", rel):
                raise ValueError(f"工程路径异常 {rel}")
            data = (folder / rel).read_bytes()
            if digest(data) != entry["sha"]:
                changed[rel] = data
    return changed


def unpack(path):
    with zipfile.ZipFile(path) as addon:
        result = {}
        for layer in ("BP", "RP"):
            part = addon.read(f"mizuno_cit_{layer.lower()}.mcpack")
            with zipfile.ZipFile(io.BytesIO(part)) as pack:
                for name in pack.namelist():
                    # The converter advances a temporary version. Keep the live
                    # manifests, translations and all executable code untouched.
                    if name.startswith(("models/", "blocks/", "textures/")):
                        result[f"packs/{layer}/{name}"] = pack.read(name)
        return result


def convert(folder, changed):
    """Run the existing converter with only the changed inputs in a private tree."""
    original = folder.parent / BASE
    before = unpack(original)
    if not changed:
        return before, {}
    with tempfile.TemporaryDirectory(prefix="mzc-export-") as tmp:
        copy = Path(tmp) / "Blockbench"
        copy.mkdir()
        for name in ("index.json", "rotation.json", "glass_cuts.json", "glass_shells.json",
                     "repack.py", "diagonal108.py", "sliceglass110.py", "layers.py",
                     "bedlayers.py", "spring.py"):
            (copy / name).write_bytes((folder / name).read_bytes())
        (copy.parent / BASE).write_bytes(original.read_bytes())
        for name, raw in changed.items():
            target = copy / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        subprocess.run([sys.executable, "-B", "-X", "utf8", "repack.py"],
                       cwd=copy, check=True, stdout=subprocess.DEVNULL)
        result = list(copy.parent.glob("Mizuno_CIT_edited_*.mcaddon"))
        if not result:
            return before, {}
        after = unpack(result[0])
    return before, {key: raw for key, raw in after.items() if before.get(key) != raw}


def glass_change(key, baseline, current, previous, desired):
    """Only change the geometry reference. Preserve cap states and permutations."""
    plain = b'"geometry.mzc.connected_glass"'
    custom = f'"geometry.mzc.{Path(key).stem}_custom"'.encode()
    variant = baseline.replace(plain, custom)
    if previous not in (digest(baseline), digest(variant)) or desired not in (baseline, variant):
        raise ValueError(f"连接模型版本不匹配 {key}")
    old, new = (plain, custom) if desired == variant else (custom, plain)
    if current is None or max(current.count(old), current.count(new)) != baseline.count(plain) or (
        old in current and new in current
    ):
        raise ValueError(f"连接方块几何引用已变动 {key}")
    return current.replace(old, new)


def plan(root, changed):
    prior = read(root / STATE)
    old = json.loads(prior) if prior is not None else {"format": 1, "outputs": {}}
    if old["format"] != 1:
        raise ValueError("不兼容的模型回写记录版本")
    if not changed and prior is None:
        return {}
    base, converted = convert(root / "outputs/1.2.5/Blockbench", changed)
    generated = {key: digest(raw) for key, raw in converted.items()}
    edits = {}
    conflicts = []
    for key in sorted(old["outputs"].keys() | generated.keys()):
        if not OUTPUT.fullmatch(key):
            raise ValueError(f"意外的导出路径 {key}")
        baseline = base.get(key)
        previous = old["outputs"].get(key, digest(baseline))
        desired = converted.get(key, baseline)
        if previous == digest(desired):
            continue  # Leave unrelated hand edits alone, including shared assets.
        dest = root / key
        if dest.resolve() != dest or not dest.parent.is_dir():
            raise ValueError(f"导出路径不存在或是链接 {key}")
        current = read(dest)
        if key.startswith("packs/BP/") and baseline and b'"geometry.mzc.connected_glass"' in baseline:
            desired = glass_change(key, baseline, current, previous, desired)
        elif current != desired and digest(current) != previous:
            conflicts.append(key)
            continue
        if current != desired:
            if desired is not None and key.endswith(".json"):
                json.loads(desired)
            edits[key] = (current, desired)
    if conflicts:
        raise ValueError("下列文件另有改动，请先合并或核对后重试。未写入任何文件。\n" + "\n".join(conflicts))
    record = {"format": 1, "inputs": {k: digest(v) for k, v in changed.items()}, "outputs": generated}
    state = (json.dumps(record, sort_keys=True, indent=2) + "\n").encode() if generated else None
    if state != prior:
        edits[STATE] = (prior, state)
    return edits


def apply(root, edits):
    """Stage both versions, atomically replace each file, revert on write errors."""
    with tempfile.TemporaryDirectory(dir=root / "tools", prefix=".models-") as tmp:
        items = []
        for n, (key, (old, new)) in enumerate(edits.items()):
            target = root / key
            if target.resolve() != target or read(target) != old:
                raise ValueError(f"文件在预览后已改变，请重试 {key}")
            paths = []
            for suffix, data in (("old", old), ("new", new)):
                path = Path(tmp) / f"{n}.{suffix}"
                if data is not None:
                    path.write_bytes(data)
                paths.append(path if data is not None else None)
            items.append((target, *paths))

        def install(source, dest):
            if source is None:
                dest.unlink()
            else:
                os.replace(source, dest)

        done = []
        try:
            for target, backup, staged in items:
                if read(target) != (None if backup is None else backup.read_bytes()):
                    raise ValueError(f"写入前文件已改变，请重试 {target}")
                install(staged, target)
                done.append((target, backup))
        except BaseException:
            failures = {}
            for target, backup in reversed(done):
                key = target.relative_to(root).as_posix()
                try:
                    if read(target) != edits[key][1]:
                        raise ValueError("回滚时检测到其他修改")
                    install(backup, target)
                except (OSError, ValueError):
                    failures[key] = backup.name if backup else None
            if failures:
                # Keep the backups for manual recovery without overwriting a
                # file that somebody else changed during the failed operation.
                recovery = Path(tmp).with_suffix(".recovery")
                Path(tmp).rename(recovery)
                (recovery / "restore.json").write_text(json.dumps(failures, indent=2), "utf-8")
                raise RuntimeError(f"无法自动回滚部分输出。请核对备份 {recovery}")
            raise


def main():
    cli = argparse.ArgumentParser(description="预览 Blockbench 工程的模型和连接贴图变动。默认不写文件。")
    cli.add_argument("--apply", action="store_true", help="应用至 packs，更新 tools/model-state.json，不改版本号")
    args = cli.parse_args()
    folder = ROOT / "outputs/1.2.5/Blockbench"
    changed = inputs(folder)
    edits = plan(ROOT, changed)
    if not edits:
        print("无待回写改动。")
        return
    for key, (old, new) in edits.items():
        print("+" if old is None else "-" if new is None else "M", key)
    if not args.apply:
        print("仅预览。确认后加 --apply 应用。")
        return
    lock = ROOT / "tools/.models.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError(f"回写进行中。若前次异常中断，请检查 {lock}") from None
    try:
        if inputs(folder) != changed:
            raise ValueError("模型在转换期间已改变，请重新运行。")
        apply(ROOT, edits)
    finally:
        lock.rmdir()
    print("回写完成。请将工程、对应的 packs 文件及模型回写记录一起提交。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        sys.exit(f"模型回写失败。{error}")
