import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from build import MAX_OLDER, PluginError, build_sound, older_versions


def entry(version, **more):
    return {"id": "a", "name": "A", "version": version, "download": f"u/a-{version}.lwp", "sha256": version, "size": 1, "format": 1, **more}


class OlderVersionsTest(unittest.TestCase):
    def test_a_new_version_keeps_the_ones_before_it(self):
        self.assertEqual(older_versions(entry("1.0"), None), [])
        first = {"version": "1.0", "download": "u/a-1.0.lwp", "sha256": "1.0", "size": 1, "format": 1}
        self.assertEqual(older_versions(entry("1.1"), entry("1.0")), [first])
        # Packed again without a new version: its history stays, and it is not in it.
        self.assertEqual(older_versions(entry("1.1"), entry("1.1", versions=[first])), [first])

    def test_only_the_last_few_stay(self):
        old = [{"version": f"1.{n}"} for n in range(9, 0, -1)]
        found = older_versions(entry("3.0"), entry("2.0", versions=old))
        self.assertEqual([v["version"] for v in found], ["2.0", "1.9", "1.8", "1.7", "1.6"])
        self.assertEqual(len(found), MAX_OLDER)


class SoundTest(unittest.TestCase):
    def build(self, folder="deep", **manifest):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp, folder)
            source.mkdir()
            Path(source, "sound.json").write_text(json.dumps(manifest), encoding="utf-8")
            entry = build_sound(source, Path(tmp), "u")
            return entry, Path(tmp, entry["download"].removeprefix("u/")).read_bytes()

    def test_the_file_is_the_one_in_the_list(self):
        logo = {"background": "#102030", "shapes": []}
        entry, data = self.build(id="deep", name="Deep", version="1.0", about="Low", logo=logo, blocks=[{"type": "gain"}])
        self.assertEqual(entry["logo"], logo)
        self.assertEqual((entry["description"], entry["size"], entry["sha256"]), ("Low", len(data), hashlib.sha256(data).hexdigest()))

    def test_what_the_list_cannot_hold_is_refused(self):
        good = {"id": "deep", "name": "Deep", "version": "1.0", "blocks": [{"type": "gain"}]}
        self.build(**good)
        for wrong in ({"id": "Deep"}, {"id": "other"}, {"name": " "}, {"version": "new"}, {"format": 2}, {"blocks": []}, {"logo": "a.png"}, {"logo": {"shapes": ["x" * 5000]}}):
            with self.assertRaises(PluginError, msg=wrong):
                self.build(**{**good, **wrong})


if __name__ == "__main__":
    unittest.main()
