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
import native_versions

APP_REPO = "cross-blip/convert-offline-android"


def published_native():
    with zipfile.ZipFile(catalog.ARCHIVE) as archive:
        index = json.loads(archive.read("repo/index-v2.json"))
    return index["packages"][catalog.NATIVE]["versions"].values()


def next_release():
    current = max(native_versions.ordinal(v["manifest"]["versionName"]) for v in published_native())
    tags = subprocess.check_output(["gh", "api", "--paginate", f"repos/{APP_REPO}/releases?per_page=100",
                                   "--jq", ".[] | select(.draft == false) | .tag_name"], text=True).splitlines()
    pending = sorted(int(t.split(".")[-1]) for t in tags if re.fullmatch(r"native-v0\.\d+", t) and int(t.split(".")[-1]) > current)
    return pending[0] if pending else None


def download(url, path):
    with urllib.request.urlopen(url, timeout=180) as response, path.open("xb") as target:
        shutil.copyfileobj(response, target, 1024 * 1024)


def candidate_assets(number, release):
    version = f"0.{number}"
    if release["draft"] or release["tag_name"] != "native-v" + version:
        raise ValueError("Unexpected GitHub release")
    assets = release["assets"]
    result = {}
    for code, abi in native_versions.codes(number).items():
        filename = native_versions.asset_name(version, abi)
        asset, = [a for a in assets if a["name"] == filename and a["state"] == "uploaded"]
        if not re.fullmatch("sha256:[a-f0-9]{64}", asset["digest"] or "") or not asset["size"] > 0:
            raise ValueError(f"No published digest for {filename}")
        result[code] = (abi, asset)
    return result


def verify_candidate(path, code, version, abi, asset):
    if path.stat().st_size != asset["size"] or "sha256:" + catalog.digest(path) != asset["digest"]:
        raise ValueError(f"APK differs from published asset: {path.name}")
    signer = subprocess.check_output(["apksigner", "verify", "--print-certs", path], text=True)
    if re.findall(r"^Signer #\d+ certificate SHA-256 digest: (\w+)$", signer, re.M) != [catalog.NATIVE_SIGNER]:
        raise ValueError("Native signing certificate changed")
    badging = subprocess.check_output(["aapt", "dump", "badging", path], text=True)
    if not badging.startswith(f"package: name='{catalog.NATIVE}' versionCode='{code}' versionName='{version}'"):
        raise ValueError("Release tag differs from Android manifest")
    native, = re.findall(r"^native-code: (.+)$", badging, re.M)
    if frozenset(re.findall(r"'([^']+)'", native)) != native_versions.ABI_SETS[abi]:
        raise ValueError(f"Wrong APK architectures: {path.name}")


def update(number):
    version = f"0.{number}"
    tag = "native-v" + version
    release = json.loads(subprocess.check_output(["gh", "api", f"repos/{APP_REPO}/releases/tags/{tag}"]))
    assets = candidate_assets(number, release)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        with zipfile.ZipFile(catalog.ARCHIVE) as archive:
            archive.extractall(work)
        repo = work / "repo"
        entries = catalog.verify(repo)
        existing = max(native_versions.ordinal(v["manifest"]["versionName"]) for v in published_native())
        if number <= existing or min(assets) <= max(native_versions.codes(existing)):
            raise ValueError("Stale candidate")
        previous = {f"{catalog.NATIVE}_{code}.apk" for code in native_versions.codes(existing)}
        for name, info, url in entries:
            if name.startswith(catalog.NATIVE + "_") and (existing <= 11 or name not in previous):
                continue
            path = repo / name
            download(url, path)
            if path.stat().st_size != info["size"] or catalog.digest(path) != info["sha256"]:
                raise ValueError(f"Previous release changed: {name}")
        expected = {}
        for code, (abi, asset) in assets.items():
            path = repo / f"{catalog.NATIVE}_{code}.apk"
            download(f"{catalog.RELEASES}/{tag}/{asset['name']}", path)
            verify_candidate(path, code, version, abi, asset)
            expected[path.name] = asset["digest"][7:]
        metadata = work / "metadata" / (catalog.NATIVE + ".yml")
        content = metadata.read_text()
        for field, value in [("CurrentVersion", repr(version)), ("CurrentVersionCode", str(max(assets)))]:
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
        indexed = {n: f["sha256"] for n, f, _ in verified}
        if any(indexed.get(name) != digest for name, digest in expected.items()):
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
