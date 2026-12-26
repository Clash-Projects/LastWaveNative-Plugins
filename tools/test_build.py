import hashlib
import io
import json
import math
import re
import struct
import tempfile
import unittest
import zipfile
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
            Path(source, "logo.png").write_bytes(b"picture")
            if "screenshots" in manifest:
                Path(source, "shot.png").write_bytes(b"picture")
            entry = build_sound(source, Path(tmp), "u", "r")
            return entry, Path(tmp, entry["download"].removeprefix("u/")).read_bytes()

    def test_the_package_is_the_one_in_the_list(self):
        entry, data = self.build(id="deep", name="Deep", version="1.0", about="Low", logo="logo.png", blocks=[{"type": "gain"}])
        self.assertEqual((entry["description"], entry["size"], entry["sha256"]), ("Low", len(data), hashlib.sha256(data).hexdigest()))
        self.assertEqual(entry["preview"], "r/sounds/deep/logo.png")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(z.namelist(), ["logo.png", "sound.json"])

    def test_screenshots_are_listed_but_not_packed(self):
        good = {"id": "deep", "name": "Deep", "version": "1.0", "logo": "logo.png", "blocks": [{"type": "gain"}]}
        entry, data = self.build(**good, screenshots=["shot.png"])
        self.assertEqual(entry["images"], ["r/sounds/deep/shot.png"])
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(z.namelist(), ["logo.png", "sound.json"])
        for wrong in ("logo.png", ["none.png"], ["../logo.png"], ["sound.json"], [1], ["logo.png"] * 9):
            with self.assertRaises(PluginError, msg=wrong):
                self.build(**good, screenshots=wrong)

    def test_what_the_list_cannot_hold_is_refused(self):
        good = {"id": "deep", "name": "Deep", "version": "1.0", "logo": "logo.png", "blocks": [{"type": "gain"}]}
        self.build(**good)
        for wrong in ({"id": "Deep"}, {"id": "other"}, {"name": " "}, {"version": "new"}, {"format": 2}, {"blocks": []},
                      {"logo": None}, {"logo": "none.png"}, {"logo": "../logo.png"}, {"logo": {"shapes": []}}):
            with self.assertRaises(PluginError, msg=wrong):
                self.build(**{**good, **wrong})


class ReverbModuleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(__file__).resolve().parent.parent / "sounds" / "reverb"
        cls.data = (cls.folder / "sound.json").read_bytes()
        cls.manifest = json.loads(cls.data)
        cls.controls = {control["id"]: control for control in cls.manifest["controls"]}

    def test_the_actual_module_builds_and_is_published_without_extra_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = build_sound(self.folder, Path(tmp), "u", "r")
            package = Path(tmp, entry["download"].removeprefix("u/")).read_bytes()
            with zipfile.ZipFile(io.BytesIO(package)) as archive:
                self.assertEqual(archive.namelist(), ["logo.png", "sound.json"])
                self.assertEqual(archive.read("sound.json"), self.data)
                self.assertEqual(archive.read("logo.png"), (self.folder / "logo.png").read_bytes())
            self.assertEqual(entry["id"], "reverb")
            self.assertEqual(entry["name"], "Afterglow Reverb")
            self.assertEqual(entry["preview"], "r/sounds/reverb/logo.png")
            self.assertEqual(entry["sha256"], hashlib.sha256(package).hexdigest())
            self.assertEqual(entry["size"], len(package))
            self.assertEqual(len(list(Path(tmp).iterdir())), 1)
        self.assertLessEqual(len(self.manifest["about"]), 160)

    def test_the_logo_is_a_small_square_png(self):
        logo = (self.folder / self.manifest["logo"]).read_bytes()
        self.assertTrue(logo.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(struct.unpack(">II", logo[16:24]), (512, 512))
        self.assertLessEqual(len(logo), 512 * 1024)

    def test_every_control_is_used_and_has_a_valid_default(self):
        self.assertEqual(len(self.controls), len(self.manifest["controls"]))
        self.assertLessEqual(len(self.controls), 16)
        references = set(re.findall(r'\$([a-z][a-z0-9_]*)', json.dumps(self.manifest["blocks"])))
        self.assertEqual(references, set(self.controls))
        for control in self.controls.values():
            with self.subTest(control=control["id"]):
                self.assertLess(control["min"], control["max"])
                self.assertTrue(math.isfinite(control["default"]))
                self.assertLessEqual(control["min"], control["default"])
                self.assertLessEqual(control["default"], control["max"])
                if control.get("scale") == "log":
                    self.assertGreater(control["min"], 0)

    def test_presets_are_complete_in_range_and_do_not_change_song_transitions(self):
        presets = self.manifest["presets"]
        self.assertEqual(len({preset["name"] for preset in presets}), len(presets))
        self.assertLessEqual(len(presets), 16)
        for preset in presets:
            with self.subTest(preset=preset["name"]):
                self.assertEqual(set(preset["values"]), set(self.controls))
                for control_id, value in preset["values"].items():
                    self.assertTrue(math.isfinite(value))
                    self.assertLessEqual(self.controls[control_id]["min"], value)
                    self.assertLessEqual(value, self.controls[control_id]["max"])
        defaults = {control_id: control["default"] for control_id, control in self.controls.items()}
        self.assertEqual(next(preset["values"] for preset in presets if preset["name"] == "Warm Hall"), defaults)
        self.assertNotIn("crossfade", self.manifest)
        self.assertNotIn("automix", self.manifest)

    def test_the_send_is_acyclic_wet_only_and_ducked_by_the_original_song(self):
        sources = {"song"}
        self.assertLessEqual(len(self.manifest["blocks"]), 48)
        for block in self.manifest["blocks"]:
            with self.subTest(block=block["id"]):
                self.assertNotIn(block["id"], sources)
                self.assertIn(block["in"], sources)
                if "with" in block:
                    self.assertIn(block["with"], sources)
                sources.add(block["id"])
        blocks = {block["id"]: block for block in self.manifest["blocks"]}
        self.assertEqual(blocks["tail"]["type"], "ambience")
        self.assertEqual(blocks["clear"]["type"], "compressor")
        self.assertEqual(blocks["clear"]["with"], "song")
        self.assertEqual(blocks["clear"]["ratio"]["from"], 1)
        self.assertEqual(self.manifest["blocks"][-1]["type"], "mix")
        self.assertEqual(blocks["output"]["in"], "song")
        self.assertEqual(blocks["output"]["with"], "clear")
        self.assertTrue(all(block["type"] in {"filter", "ambience", "compressor", "mix", "delay", "width"} for block in blocks.values()))

    def test_zero_reverb_is_unity_dry_and_more_reverb_leaves_summing_headroom(self):
        output = self.manifest["blocks"][-1]
        self.assertEqual(self.controls["amount"]["min"], 0)
        self.assertEqual(output["withLevel"], "$amount")
        self.assertEqual(output["level"]["by"], "$amount")
        self.assertEqual(output["level"]["from"], 1)
        self.assertGreater(output["level"]["to"], 0)
        self.assertLess(output["level"]["to"], 1)


if __name__ == "__main__":
    unittest.main()
