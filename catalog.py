"""Package an offline-signed catalog or build the public GitHub Pages site."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
import native_versions
from mirror_icons import FLAT_ICON, icon_entries, normalize, sign

APP = "org.offlineconvert.android"
NATIVE = APP + ".nativeapp"
RELEASES = "https://github.com/cross-blip/convert-offline-android/releases/download"
REPO_URL = "https://github.com/cross-blip/convert-offline-fdroid/releases/download/repo"
FINGERPRINT = "48FF9F1CEBD7A0351572448B18EE59967B3ED9F37E3783BAB593A29289A137FD"
APP_SIGNER = "f5ce7fd1c68ce5c33022f8c2d3ce4899c5d5f1fc2e5fb99fb6a39955cbee2cec"
LEGACY_NATIVE_SIGNER = "1c1a47fbafec54a0f4dfc1e5bf6f86abd9f14b88442d69809c764185d6ae3015"
NATIVE_SIGNER = "0283ec2e8fa68d852e4590e4310cd6f412c7d61ddcaf015f968408c42e42c49f"
ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "catalog.zip"
PUBLIC_FILES = ("icon.png", "config/*/*.yml", "config/*.yml", "metadata/*.yml", "metadata/*/*/*.txt", "metadata/*/*/*.png",
                "repo/entry.jar", "repo/entry.json", "repo/index.jar", "repo/index.xml",
                "repo/index-v1.jar", "repo/index-v1.json", "repo/index-v2.json",
                "repo/index.html", "repo/index.css", "repo/index.png", "repo/icons*/*.png",
                "repo/*/*/*.png", "repo/diff/*.json", "repo/fdroid-icon-*.png")


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def verify(repo):
    cert = ROOT / "repository.der"
    if digest(cert).upper() != FINGERPRINT:
        raise ValueError("Unexpected repository certificate")
    with tempfile.TemporaryDirectory() as temp:
        trust = str(Path(temp) / "public-trust.p12")
        # This temporary trust store contains only the public certificate.
        args = ["-keystore", trust, "-storepass", "public-trust"]
        subprocess.run(["keytool", "-importcert", "-noprompt", "-alias", "repo", "-file", cert, *args], check=True)
        subprocess.run(["jarsigner", "-verify", "-strict", *args, repo / "entry.jar", "repo"], check=True)
    with zipfile.ZipFile(repo / "entry.jar") as signed:
        entry = json.loads(signed.read("entry.json"))
    if entry.get("diffs"):
        raise ValueError("Build the catalog in a fresh directory so clients request the full index")
    index = repo / "index-v2.json"
    if entry["index"]["name"] != "/index-v2.json" or digest(index) != entry["index"]["sha256"]:
        raise ValueError("Index hash differs from the signed entry")
    catalog = json.loads(index.read_text())
    if set(catalog["packages"]) != {APP, NATIVE} or catalog["repo"]["address"] != REPO_URL:
        raise ValueError("Unexpected catalog contents")
    packages = catalog["packages"]
    entries = []
    for package, info in packages.items():
        if not info["versions"]:
            raise ValueError(f"No versions for {package}")
        native_groups = {}
        for version in info["versions"].values():
            manifest, file = version["manifest"], version["file"]
            signer = APP_SIGNER
            if package == NATIVE:
                signer = LEGACY_NATIVE_SIGNER if manifest["versionCode"] <= 11 else NATIVE_SIGNER
            if manifest["signer"]["sha256"] != [signer]:
                raise ValueError(f"Unexpected signer for {package}")
            ver = manifest["versionName"]
            name = f"{package}_{int(manifest['versionCode'])}.apk"
            if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", ver) or file["name"] != "/" + name:
                raise ValueError(f"Unexpected release name for {package}")
            if package == NATIVE:
                asset = native_versions.source_asset(manifest)
                native_groups.setdefault(native_versions.ordinal(ver), []).append(manifest["versionCode"])
                tag = "native-v"
            else:
                asset = f"Convert-Offline-{ver}.apk"
                tag = "v"
            entries.append((name, file, f"{RELEASES}/{tag}{ver}/{asset}"))
        for number, present in native_groups.items():
            if sorted(present) != sorted(native_versions.codes(number)):
                raise ValueError(f"Incomplete signed Android variant set: 0.{number}")
    return entries


def pack(work):
    repo = work / "repo"
    entries = verify(repo)
    for name, file, url in entries:
        path = work / "repo" / name
        if path.stat().st_size != file["size"] or digest(path) != file["sha256"]:
            raise ValueError(f"APK hash mismatch: {name}")
    if normalize(repo):
        sign(work)
        if verify(repo) != entries:
            raise ValueError("Icon normalization changed signed APK records")
    write_archive(work)


def write_archive(work):
    temp = ARCHIVE.with_suffix(".tmp")
    with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted({p for pattern in PUBLIC_FILES for p in work.glob(pattern)}):
            z.write(path, path.relative_to(work))
    temp.replace(ARCHIVE)


def mirror_matches(assets):
    """Compare every public index and catalog APK with the mirror's asset metadata."""
    published = {a["name"]: (a["size"], a["digest"]) for a in assets}
    indexes = ("entry.jar", "entry.json", "index.jar", "index.xml",
               "index-v1.jar", "index-v1.json", "index-v2.json")
    with zipfile.ZipFile(ARCHIVE) as archive:
        for name in indexes:
            data = archive.read("repo/" + name)
            if published.get(name) != (len(data), "sha256:" + hashlib.sha256(data).hexdigest()):
                return False
        catalog = json.loads(archive.read("repo/index-v2.json"))
        for icon in icon_entries(catalog):
            name = icon["name"]
            if not FLAT_ICON.fullmatch(name):
                return False
            data = archive.read("repo" + name)
            if hashlib.sha256(data).hexdigest() != icon["sha256"]:
                return False
            if published.get(name[1:]) != (icon["size"], "sha256:" + icon["sha256"]):
                return False
    for app in catalog["packages"].values():
        for version in app["versions"].values():
            file = version["file"]
            if published.get(file["name"].lstrip("/")) != (file["size"], "sha256:" + file["sha256"]):
                return False
    return True


def build(site):
    site.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(ARCHIVE) as z:
        for name in z.namelist():
            if name.startswith("repo/"):
                z.extract(name, site)
    repo = site / "repo"
    for name, file, url in verify(repo):
        apk = repo / name
        with urllib.request.urlopen(url, timeout=180) as response, apk.open("xb") as out:
            shutil.copyfileobj(response, out, 1024 * 1024)
        if apk.stat().st_size != file["size"] or digest(apk) != file["sha256"]:
            raise ValueError(f"Downloaded release differs from the signed catalog: {name}")
        print(f"Verified {name}", flush=True)
    (site / "index.html").write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=repo/"><title>Convert Offline F-Droid</title><a href="repo/">Convert Offline F-Droid repository</a></html>\n')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["pack", "build", "check-mirror"])
    parser.add_argument("directory", type=Path, nargs="?")
    args = parser.parse_args()
    if args.command == "check-mirror":
        raise SystemExit(0 if mirror_matches(json.load(sys.stdin)["assets"]) else 1)
    if args.directory is None:
        parser.error("a directory is required for " + args.command)
    (pack if args.command == "pack" else build)(args.directory)
