"""Integration: use real SDK signing and fdroidserver, with local release assets."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch
import zipfile

import catalog
import native_versions as native
import sync_native as sync


def run(*argv, **kwargs):
    return subprocess.check_output(argv, **kwargs)


with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    sdk = Path(os.environ["ANDROID_HOME"])
    build = sdk / "build-tools/35.0.0"
    envpath = str(build) + os.pathsep + os.environ["PATH"]
    os.environ["PATH"] = envpath
    cert = root / "repository.der"
    for alias in ("repo", "app"):
        run("keytool", "-genkeypair", "-keystore", str(root / f"{alias}.p12"),
            "-storepass", "fixture-only", "-alias", alias, "-dname", f"CN=Test {alias}", "-keyalg", "RSA")
    cert.write_bytes(run("keytool", "-exportcert", "-keystore", str(root / "repo.p12"), "-storepass", "fixture-only", "-alias", "repo"))
    catalog.ROOT = root
    catalog.ARCHIVE = root / "catalog.zip"
    catalog.FINGERPRINT = catalog.digest(cert).upper()
    assets = {}

    def apk(name, package, version, code, abis, tag):
        manifest = root / "AndroidManifest.xml"
        manifest.write_text(f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{package}" android:versionCode="{code}" android:versionName="{version}"><uses-sdk android:minSdkVersion="28" android:targetSdkVersion="35"/><application android:label="Fixture"/></manifest>')
        unsigned = root / "unsigned.apk"
        run("aapt2", "link", "-I", str(sdk / "platforms/android-35/android.jar"),
            "--manifest", str(manifest), "-o", str(unsigned))
        with zipfile.ZipFile(unsigned, "a") as z:
            for abi in abis:
                z.writestr(f"lib/{abi}/libfixture.so", b"ABI fixture")
        p = root / name
        run("apksigner", "sign", "--ks", str(root / "app.p12"), "--ks-pass", "pass:fixture-only",
            "--v4-signing-enabled", "false", "--out", str(p), str(unsigned))
        unsigned.unlink()
        if not assets:
            import re
            signing = run("apksigner", "verify", "--print-certs", str(p), text=True)
            catalog.APP_SIGNER = catalog.NATIVE_SIGNER = re.search(r"certificate SHA-256 digest: (\w+)", signing)[1]
        assets[(tag, name)] = p
        return p

    work = root / "old"
    repo = work / "repo"
    repo.mkdir(parents=True)
    metadata = work / "metadata"
    metadata.mkdir()
    for package, code, ver, name, abis, tag in (
        (catalog.APP, 6, "1.2.3", "Convert-Offline-1.2.3.apk", set(), "v1.2.3"),
        (catalog.NATIVE, 12, "0.12", native.asset_name("0.12", None), set(native.ABI_ORDER), "native-v0.12"),
    ):
        shutil.copyfile(apk(name, package, ver, code, abis, tag), repo / f"{package}_{code}.apk")
        (metadata / f"{package}.yml").write_text(f'AutoName: Fixture\nCurrentVersion: "{ver}"\nCurrentVersionCode: {code}\nAllowedAPKSigningKeys: {catalog.NATIVE_SIGNER}\n')
    (work / "icon.png").write_bytes(__import__("base64").b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jY1sAAAAASUVORK5CYII="))
    conf = root / "repository.yml"
    conf.write_text(f"repo_name: Fixture\nrepo_description: Migration integration\nrepo_url: {catalog.REPO_URL}\nrepo_icon: icon.png\nrepo_keyalias: repo\nkeystore: {root / 'repo.p12'}\nkeystorepass: fixture-only\nkeypass: fixture-only\narchive_older: 0\nnonstandardwebroot: true\n")
    (work / "config.yml").write_bytes(conf.read_bytes())
    (work / "config.yml").chmod(0o600)
    run("fdroid", "update", "--pretty", cwd=work)
    catalog.pack(work)

    def copy_fixture(url, dest):
        tag, name = url.split("/")[-2:]
        shutil.copyfile(assets[(tag, name)], dest)

    for number in (13, 14):
        ver, tag = f"0.{number}", f"native-v0.{number}"
        release = {"draft": False, "tag_name": tag, "assets": []}
        for code, abi in native.codes(number).items():
            path = apk(native.asset_name(ver, abi), catalog.NATIVE, ver, code, native.ABI_SETS[abi], tag)
            release["assets"].append({"name": path.name, "size": path.stat().st_size,
                                     "digest": "sha256:" + catalog.digest(path), "state": "uploaded"})

        real = subprocess.check_output

        def fixture_api(args, *a, **kw):
            if args[0] != "gh":
                return real(args, *a, **kw)
            if "--paginate" in args:
                return "native-v0.12\nnative-v0.13\nnative-v0.14\n"
            assert args[-1].endswith("/tags/" + tag)
            return __import__("json").dumps(release)

        with patch.object(sync, "download", copy_fixture), patch.object(subprocess, "check_output", fixture_api):
            assert sync.next_release() == number
            sync.update(number)
        with tempfile.TemporaryDirectory() as extracted:
            with zipfile.ZipFile(catalog.ARCHIVE) as archive:
                archive.extractall(extracted)
            entries = catalog.verify(Path(extracted) / "repo")
            for name, info, url in entries:
                assert catalog.digest(assets[tuple(url.split("/")[-2:])]) == info["sha256"], name
            assert all(any(n == f"{catalog.NATIVE}_{c}.apk" for n, *_ in entries) for c in native.codes(number))
    print("Both consecutive signed imports passed with canonical ABI download paths.")
