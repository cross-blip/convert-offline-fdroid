"""Import the next developer-signed Native release into the existing signed catalog."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
import catalog
import mirror_icons

APP_REPO = "cross-blip/convert-offline-android"


def next_release():
    with zipfile.ZipFile(catalog.ARCHIVE) as archive:
        index = json.loads(archive.read("repo/index-v2.json"))
    versions = index["packages"][catalog.NATIVE]["versions"]
    current = max(v["manifest"]["versionCode"] for v in versions.values())
    tags = subprocess.check_output(["gh", "api", "--paginate", f"repos/{APP_REPO}/releases?per_page=100",
                                   "--jq", ".[] | select(.draft == false) | .tag_name"], text=True).splitlines()
    pending = sorted(int(t.split(".")[-1]) for t in tags if re.fullmatch(r"native-v0\.\d+", t) and int(t.split(".")[-1]) > current)
    return pending[0] if pending else None


def download(url, path):
    with urllib.request.urlopen(url, timeout=180) as response, path.open("xb") as target:
        shutil.copyfileobj(response, target, 1024 * 1024)


def update(code):
    version = f"0.{code}"
    tag = "native-v" + version
    filename = f"Convert-Offline-Native-{version}.apk"
    release = json.loads(subprocess.check_output(["gh", "api", f"repos/{APP_REPO}/releases/tags/{tag}"]))
    asset, = [a for a in release["assets"] if a["name"] == filename]
    if release["draft"] or not re.fullmatch("sha256:[a-f0-9]{64}", asset["digest"] or ""):
        raise ValueError("Release has no published immutable digest")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        with zipfile.ZipFile(catalog.ARCHIVE) as archive:
            archive.extractall(work)
        repo = work / "repo"
        entries = catalog.verify(repo)
        existing = max(int(n.split("_")[-1][:-4]) for n, _, _ in entries if n.startswith(catalog.NATIVE + "_"))
        if code <= existing:
            raise ValueError("Stale candidate")
        for name, info, url in entries:
            if name.startswith(catalog.NATIVE + "_") and (existing <= 11 or name != f"{catalog.NATIVE}_{existing}.apk"):
                continue
            path = repo / name
            download(url, path)
            if path.stat().st_size != info["size"] or catalog.digest(path) != info["sha256"]:
                raise ValueError(f"Previous release changed: {name}")
        path = repo / f"{catalog.NATIVE}_{code}.apk"
        download(f"{catalog.RELEASES}/{tag}/{filename}", path)
        if path.stat().st_size != asset["size"] or "sha256:" + catalog.digest(path) != asset["digest"]:
            raise ValueError("APK differs from published asset")
        signer = subprocess.check_output(["apksigner", "verify", "--print-certs", path], text=True)
        if re.findall(r"^Signer #\d+ certificate SHA-256 digest: (\w+)$", signer, re.M) != [catalog.NATIVE_SIGNER]:
            raise ValueError("Native signing certificate changed")
        badging = subprocess.check_output(["aapt", "dump", "badging", path], text=True)
        if not badging.startswith(f"package: name='{catalog.NATIVE}' versionCode='{code}' versionName='{version}'"):
            raise ValueError("Release tag differs from Android manifest")
        metadata = work / "metadata" / (catalog.NATIVE + ".yml")
        content = metadata.read_text()
        for field, value in [("CurrentVersion", repr(version)), ("CurrentVersionCode", str(code))]:
            content, count = re.subn(rf"^{field}:.*$", f"{field}: {value}", content, flags=re.M)
            if count != 1:
                raise ValueError(field)
        content, count = re.subn(r"^AllowedAPKSigningKeys:.*$", f"AllowedAPKSigningKeys: {catalog.NATIVE_SIGNER}", content, flags=re.M)
        if count != 1:
            raise ValueError("AllowedAPKSigningKeys")
        metadata.write_text(content)
        shutil.copyfile(catalog.ROOT / "repository.yml", work / "config.yml")
        (work / "config.yml").chmod(0o600)
        subprocess.run(["fdroid", "update", "--pretty"], cwd=work, check=True)
        verified = catalog.verify(repo)
        if not any(n == path.name and f["sha256"] == asset["digest"][7:] for n, f, _ in verified):
            raise ValueError("New APK missing from signed index")
        if {n for n, _, _ in verified} != {a.name for a in repo.glob("*.apk")}:
            raise ValueError("Incomplete signed index")
        catalog.pack(work)


def refresh_icons():
    """Migrate the existing signed catalog without downloading or changing any APK."""
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        with zipfile.ZipFile(catalog.ARCHIVE) as archive:
            archive.extractall(work)
        repo = work / "repo"
        old_entries = catalog.verify(repo)
        if mirror_icons.normalize(repo):
            shutil.copyfile(catalog.ROOT / "repository.yml", work / "config.yml")
            (work / "config.yml").chmod(0o600)
            mirror_icons.sign(work)
            if catalog.verify(repo) != old_entries:
                raise ValueError("Icon migration changed signed APK records")
            catalog.write_archive(work)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-code", type=int)
    parser.add_argument("--refresh-icons", action="store_true")
    args = parser.parse_args()
    if args.import_code:
        update(args.import_code)
    elif args.refresh_icons:
        refresh_icons()
    else:
        print(next_release() or "")
