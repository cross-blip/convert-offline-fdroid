import hashlib
import unittest
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory

import catalog
import native_versions as nv
import sync_native as sync


class NativeVariants(unittest.TestCase):
    @staticmethod
    def release(n):
        return {"draft": False, "tag_name": f"native-v0.{n}", "assets": [
            {"name": nv.asset_name(f"0.{n}", abi), "size": 1,
             "digest": "sha256:" + hashlib.sha256(b"a").hexdigest(), "state": "uploaded"}
            for abi in nv.codes(n).values()
        ]}

    def test_two_releases_and_all_platforms(self):
        for old, new in [(12, 13), (13, 14)]:
            assets = sync.candidate_assets(new, self.release(new))
            self.assertLess(max(nv.codes(old)), min(assets))
            prior = [{"manifest": {"versionName":f"0.{old}", "versionCode":code}} for code in nv.codes(old)]
            tags = "native-v0.12\nnative-v0.13\nnative-v0.14\n"
            with patch("sync_native.published_native", return_value=prior), patch("sync_native.subprocess.check_output", return_value=tags):
                self.assertEqual(sync.next_release(), new)
            for code, (abi, asset) in assets.items():
                signed = {"versionName":f"0.{new}", "versionCode":code, "nativecode":list(nv.ABI_SETS[abi])}
                self.assertEqual(nv.source_asset(signed), asset["name"])
                with TemporaryDirectory() as td:
                    path = Path(td) / "sample.apk"
                    path.write_bytes(b"a")
                    badging = f"package: name='{catalog.NATIVE}' versionCode='{code}' versionName='0.{new}'\n"
                    badging += "native-code: " + " ".join(repr(arch) for arch in nv.ABI_SETS[abi])
                    outputs = [f"Signer #1 certificate SHA-256 digest: {catalog.NATIVE_SIGNER}", badging]
                    with patch("sync_native.subprocess.check_output", side_effect=outputs):
                        sync.verify_candidate(path, code, f"0.{new}", abi, asset)

    def test_incomplete_release(self):
        release = self.release(13)
        release["assets"].pop()
        with self.assertRaises(ValueError):
            sync.candidate_assets(13, release)

    def test_index_wrong_abi(self):
        with self.assertRaises(ValueError):
            nv.source_asset({"versionName":"0.13", "versionCode":1302, "nativecode":["armeabi-v7a"]})


if __name__ == "__main__":
    unittest.main()
