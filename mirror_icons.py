"""Normalize F-Droid v2 icon paths for a flat GitHub release mirror."""
import hashlib
import json
import re
import time
from pathlib import Path

FLAT_ICON = re.compile(r"/fdroid-icon-[0-9a-f]{64}\.png")


def icon_entries(index):
    yield from index["repo"].get("icon", {}).values()
    for app in index["packages"].values():
        yield from app["metadata"].get("icon", {}).values()


def normalize(repo, *, timestamp=None):
    index_file, entry_file = (repo / n for n in ("index-v2.json", "entry.json"))
    index = json.loads(index_file.read_text())
    entry = json.loads(entry_file.read_text())
    if entry.get("diffs") or entry["index"]["name"] != "/index-v2.json":
        raise ValueError("Expected a full v2 index")
    by_digest = {}
    for path in repo.rglob("*.png"):
        if path.is_file():
            data = path.read_bytes()
            by_digest[hashlib.sha256(data).hexdigest()] = data
    changed = False
    for icon in icon_entries(index):
        digest = icon["sha256"]
        data = by_digest.get(digest)
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or data is None or len(data) != icon["size"]:
            raise ValueError(f"Missing or invalid PNG for {icon['name']}")
        name = f"/fdroid-icon-{digest}.png"
        (repo / name[1:]).write_bytes(data)
        changed |= icon["name"] != name
        icon["name"] = name
    if changed:
        now = int(time.time() * 1000) if timestamp is None else timestamp
        entry["timestamp"] = index["repo"]["timestamp"] = max(now, entry["timestamp"] + 1)
        data = (json.dumps(index, ensure_ascii=False, indent=2) + "\n").encode()
        index_file.write_bytes(data)
        entry["index"].update(size=len(data), sha256=hashlib.sha256(data).hexdigest())
        entry_file.write_text(json.dumps(entry, indent=2) + "\n")
    return changed


def sign(work):
    # Use the same F-Droid implementation and configuration as normal publishing.
    import subprocess
    import sys
    subprocess.run([sys.executable, str(Path(__file__).resolve()), "--sign-entry"],
                   cwd=work, check=True)


if __name__ == "__main__":
    import sys
    from fdroidserver import common, signindex
    if sys.argv[1:] != ["--sign-entry"]:
        raise SystemExit("Expected --sign-entry")
    signindex.config = common.read_config()
    signindex.sign_index("repo", "entry.json")
