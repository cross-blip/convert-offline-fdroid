import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from unittest.mock import patch

import catalog
import mirror_icons


class FlatIconTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        with zipfile.ZipFile(catalog.ARCHIVE) as archive:
            archive.extractall(self.work)
        self.repo = self.work / "repo"
        self.index = self.repo / "index-v2.json"

    def test_signed_payload_preserves_apk_records(self):
        # Force the historical path if running against an already migrated catalog.
        expected = json.loads(self.index.read_text())
        starting = copy.deepcopy(expected)
        for icon in mirror_icons.icon_entries(starting):
            icon["name"] = "/nested/path.png"
        self.index.write_text(json.dumps(starting))
        self.assertTrue(mirror_icons.normalize(self.repo, timestamp=1))
        output = json.loads(self.index.read_bytes())
        self.assertEqual(output["repo"]["address"], expected["repo"]["address"])
        for app, info in output["packages"].items():
            self.assertEqual(info["versions"], expected["packages"][app]["versions"])
        entry = json.loads((self.repo / "entry.json").read_text())
        self.assertEqual(entry["timestamp"], output["repo"]["timestamp"])
        self.assertGreater(entry["timestamp"], expected["repo"]["timestamp"])
        self.assertEqual(entry["index"]["sha256"], catalog.digest(self.index))
        for icon in mirror_icons.icon_entries(output):
            self.assertRegex(icon["name"], mirror_icons.FLAT_ICON)
            self.assertEqual(icon["sha256"], catalog.digest(self.repo / icon["name"][1:]))
        self.assertFalse(mirror_icons.normalize(self.repo))

    def test_mirror_requires_icons_with_signed_digests(self):
        mirror_icons.normalize(self.repo)
        path = self.work / "fixture.zip"
        with patch.object(catalog, "ARCHIVE", path):
            catalog.write_archive(self.work)
            with zipfile.ZipFile(path) as archive:
                assets = [
                    {"name": f.name, "size": len(b), "digest": "sha256:" + hashlib.sha256(b).hexdigest()}
                    for n in archive.namelist() if n.startswith("repo/") and (f := Path(n)).parent == Path("repo")
                    for b in [archive.read(n)]
                ]
            data = json.loads(self.index.read_bytes())
            for app in data["packages"].values():
                for v in app["versions"].values():
                    file = v["file"]
                    assets.append({"name": file["name"][1:], "size": file["size"], "digest": "sha256:" + file["sha256"]})
            self.assertTrue(catalog.mirror_matches(assets))
            self.assertFalse(catalog.mirror_matches([a for a in assets if not a["name"].startswith("fdroid-icon-")]))

    def test_migration_rejects_unknown_icon_content(self):
        index = json.loads(self.index.read_bytes())
        next(mirror_icons.icon_entries(index))["sha256"] = "0" * 64
        self.index.write_text(json.dumps(index))
        with self.assertRaisesRegex(ValueError, "invalid PNG"):
            mirror_icons.normalize(self.repo)


if __name__ == "__main__":
    unittest.main()
