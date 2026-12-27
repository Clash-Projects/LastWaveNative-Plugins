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

from build import MAX_OLDER, PluginError, build_skin, build_sound, older_versions, shared_font_files
from lint import SCREENS, SIDEWAYS, contrast, offered, page_warnings, resolved, rgb, visible, walk_dicts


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


class SharedFontTest(unittest.TestCase):
    def test_opt_in_is_explicit_and_does_not_accept_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp, "skin")
            self.assertEqual(shared_font_files(folder, {}), {})
            for name in ("../misprint/fonts", "dm-mono.ttf", True, {}):
                with self.assertRaisesRegex(PluginError, "unknown sharedFont"):
                    shared_font_files(folder, {"sharedFont": name})

    def test_missing_licence_or_conflicting_local_file_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp, "skin")
            source = Path(tmp, "misprint", "fonts")
            source.mkdir(parents=True)
            (source / "DMMono-Medium.ttf").write_bytes(b"font")
            manifest = {"sharedFont": "dm-mono"}
            with self.assertRaisesRegex(PluginError, "OFL-DMMono"):
                shared_font_files(folder, manifest)
            (source / "OFL-DMMono.txt").write_text("licence")
            (folder / "fonts").mkdir(parents=True)
            (folder / "fonts" / "DMMono-Medium.ttf").write_bytes(b"local")
            with self.assertRaisesRegex(PluginError, "overwrite"):
                shared_font_files(folder, manifest)


class TerminalSkinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(__file__).resolve().parent.parent / "skins" / "terminal-ui"
        cls.skin = json.loads((cls.folder / "skin.json").read_text(encoding="utf-8"))
        cls.settings = {setting["id"]: setting for setting in cls.skin["settings"]}

    def test_package_has_the_font_licence_and_all_referenced_shaders(self):
        fonts = self.folder.parent / "misprint" / "fonts"
        font = self.skin["theme"]["font"]
        self.assertEqual(self.skin["startup"]["font"], font)
        shaders = {value for obj in walk_dicts(self.skin) for value in obj.values()
                   if isinstance(value, str) and value.endswith(".agsl")}
        with tempfile.TemporaryDirectory() as tmp:
            entry = build_skin(self.folder, Path(tmp), "u", "r")
            with zipfile.ZipFile(Path(tmp, entry["download"].removeprefix("u/"))) as archive:
                licence = "fonts/OFL-DMMono.txt"
                self.assertEqual(set(archive.namelist()), {"skin.json", font, licence, *shaders})
                for name in (font, licence):
                    self.assertEqual(archive.read(name), (fonts / Path(name).name).read_bytes())
                for name in shaders:
                    self.assertIn(b"half4 main(float2", archive.read(name))
                    self.assertLessEqual(archive.getinfo(name).file_size, 64 * 1024)

    def test_color_choices_match_swatches_and_keep_text_readable(self):
        choices = self.settings["scheme"]["choices"]
        swatches = {o["action"].split("=")[1]: o for o in walk_dicts(self.skin["sheets"])
                    if o.get("action", "").startswith("set:scheme=")}
        self.assertEqual(set(swatches), {choice["id"] for choice in choices})
        self.assertEqual(len(swatches), len(choices))
        for choice in choices:
            with self.subTest(scheme=choice["name"]):
                patch = choice["patch"]
                colors = patch["theme"]["colors"]
                player = patch["player"]
                self.assertEqual(colors["accent"], "#" + choice["id"])
                self.assertEqual(colors["background"], swatches[choice["id"]]["color"])
                self.assertEqual(player["background"]["color"], colors["background"])
                self.assertEqual(player["foreground"], colors["ink"])
                self.assertEqual(player["accent"], colors["accent"])
                for paper in ("background", "surface", "container"):
                    for ink in ("ink", "muted", "accent", "error"):
                        self.assertGreaterEqual(contrast(rgb(colors[ink]), rgb(colors[paper])), 4.5, (ink, paper))
                    self.assertGreaterEqual(contrast(rgb(colors["line"]), rgb(colors[paper])), 3, paper)
                self.assertGreaterEqual(contrast(rgb(colors["onAccent"]), rgb(colors["accent"])), 4.5)

    def test_each_play_key_has_one_contrasting_glyph_per_state_and_scheme(self):
        player = self.skin["player"]
        for choice in self.settings["scheme"]["choices"]:
            for layout in (player["elements"], player["landscape"], self.skin["miniPlayer"]["blocks"]):
                settings = [{**self.settings["scheme"], "default": choice["id"]}]
                buttons = [e for e in walk_dicts(resolved({"settings": settings, "layout": layout})["layout"])
                           if e.get("action") == "play"]
                self.assertEqual(len(buttons), 1)
                button = buttons[0]
                self.assertEqual(button["color"], choice["id"])
                for state in ("playing", "paused"):
                    with self.subTest(scheme=choice["name"], state=state):
                        glyphs = [e for e in button["children"] if state in e["when"] and False not in e["when"]]
                        self.assertEqual(len(glyphs), 1)
                        self.assertGreaterEqual(contrast(rgb(glyphs[0]["color"]), rgb("#" + button["color"])), 4.5)

    def test_player_styles_keep_transport_in_both_orientations(self):
        # SkinPlayers resolves the root player's variants only with a players array.
        self.assertIsInstance(self.skin["players"], list)
        variants = self.skin["player"]["variants"]
        self.assertEqual({v["id"] for v in variants}, {"glyph", "platter", "spool", "scope", "script"})
        required = {"play", "previous", "next", "shuffle", "repeat", "seekbar", "like", "queue", "lyrics",
                    "collapse", "menu", "quality", "sheet:console"}
        for variant in variants:
            self.assertEqual(variant["id"], variant["values"]["face"])
            settings = [{**s, "default": variant["values"].get(s["id"], s["default"])} for s in self.settings.values()]
            player = resolved({**self.skin, "settings": settings})["player"]
            for key, screens in (("elements", SCREENS), ("landscape", SIDEWAYS)):
                for name, screen in screens.items():
                    with self.subTest(style=variant["id"], screen=name):
                        self.assertFalse(required - offered(player[key], screen))
                        types = {e["type"] for e in visible(player[key], screen)}
                        self.assertEqual("visualizer" in types, variant["id"] == "scope")
                        self.assertEqual("lyrics" in types, variant["id"] == "script")
                        # The host checks for visualizers and lyrics even inside hidden containers.
                        # A spacer leaves those children out of the parsed player entirely.
                        for e in walk_dicts(player[key]):
                            if "lyrics" in e:
                                self.assertEqual(e["type"], "lyrics" if variant["id"] == "script" else "spacer")
                            if any(child["type"] == "visualizer" for child in e.get("children", [])):
                                self.assertEqual(e["type"], "stack" if variant["id"] == "scope" else "spacer")

    def test_no_player_or_sheet_controls_are_discarded_by_skin_nest(self):
        def count(elements, depth=0):
            self.assertLessEqual(len(elements), 64)
            self.assertLessEqual(depth, 5)
            return len(elements) + sum(count(e["children"], depth + 1) for e in elements if e.get("children"))

        player = self.skin["player"]
        for page in (player["elements"], player["landscape"], self.skin["miniPlayer"]["blocks"],
                     *(sheet["elements"] for sheet in self.skin["sheets"])):
            self.assertLessEqual(count(page), 200)


class FerroSkinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(__file__).resolve().parent.parent / "skins" / "ferro"
        cls.skin = json.loads((cls.folder / "skin.json").read_text(encoding="utf-8"))
        cls.settings = {s["id"]: s for s in cls.skin["settings"]}

    def test_package_includes_all_referenced_shaders_and_licensed_font(self):
        font = "fonts/FamiljenGrotesk-SemiBold.ttf"
        licence = "fonts/OFL-FamiljenGrotesk.txt"
        for part in (self.skin["startup"], self.skin["theme"], self.skin["theme"]["lyrics"], self.skin["theme"]["queue"]):
            self.assertEqual(part["font"], font)
        shaders = {value for obj in walk_dicts(self.skin) for value in obj.values()
                   if isinstance(value, str) and value.endswith(".agsl")}
        with tempfile.TemporaryDirectory() as tmp:
            entry = build_skin(self.folder, Path(tmp), "u", "r")
            with zipfile.ZipFile(Path(tmp, entry["download"].removeprefix("u/"))) as archive:
                self.assertEqual(set(archive.namelist()), {"skin.json", font, licence, *shaders})
                for name in (font, licence):
                    self.assertEqual(archive.read(name), (self.folder.parent / "misprint" / name).read_bytes())
                for name in shaders:
                    code = archive.read(name)
                    self.assertIn(b"half4 main(float2", code)
                    self.assertLessEqual(len(code), 64 * 1024)
                    # Only the opt-in refractive cover requires Android's content sampler.
                    self.assertEqual(b"uniform shader content" in code, name == "shaders/lens.agsl")

    def test_finishes_keep_contrast_and_blend_artwork_into_the_player(self):
        swatches = {item["action"].split("=")[1]: item for item in walk_dicts(self.skin["sheets"])
                    if item.get("action", "").startswith("set:finish=")}
        choices = self.settings["finish"]["choices"]
        self.assertEqual(len(choices), 8)
        self.assertEqual(set(swatches), {c["id"] for c in choices})
        light = 0
        for choice in choices:
            with self.subTest(finish=choice["name"]):
                patch = choice["patch"]
                colors = patch["theme"]["colors"]
                player = patch["player"]
                ground = player["artwork"]["shader"]["uniforms"]
                paper = colors["background"]
                light += contrast(rgb(paper), rgb("#000")) > contrast(rgb(paper), rgb("#fff"))
                self.assertEqual(colors["accent"], "#" + choice["id"])
                self.assertEqual(paper, swatches[choice["id"]]["color"])
                self.assertEqual(paper, player["background"]["color"])
                self.assertEqual(rgb(paper), [ground["ground" + k] / 255 for k in "RGB"])
                self.assertEqual(colors["ink"], player["foreground"])
                self.assertEqual(colors["accent"], player["accent"])
                self.assertEqual(colors["ink"], patch["miniPlayer"]["foreground"])
                for surface in ("background", "surface", "container"):
                    for ink in ("ink", "muted", "accent", "error"):
                        self.assertGreaterEqual(contrast(rgb(colors[ink]), rgb(colors[surface])), 4.5, (ink, surface))
                    self.assertGreaterEqual(contrast(rgb(colors["line"]), rgb(colors[surface])), 3, surface)
                self.assertGreaterEqual(contrast(rgb(colors["onAccent"]), rgb(colors["accent"])), 4.5)
        self.assertEqual(light, 4)

    def test_variants_offer_native_actions_and_their_own_cover_in_both_orientations(self):
        self.assertIsInstance(self.skin["players"], list)  # SkinPlayers needs this to read variants.
        portrait = {**SCREENS, "compact": (320, 550, 1.0), "tablet": (800, 1220, 1.3)}
        landscape = {**SIDEWAYS, "compact landscape": (568, 280, 1.3), "wide tablet": (1280, 748, 1.3)}
        variants = self.skin["player"]["variants"]
        self.assertEqual({v["id"] for v in variants}, {"mercury", "horizon", "titanium", "glass", "singularity"})
        required = {"previous", "play", "next", "shuffle", "repeat", "like", "queue", "lyrics", "collapse", "menu",
                    "speed", "quality", "bestpart", "seekbar", "sheet:mix", "sheet:finishes"}
        for variant in variants:
            face = variant["id"]
            self.assertEqual(variant["values"]["face"], face)
            self.assertLessEqual(variant["values"].keys(), self.settings.keys())
            shader = "lens" if face == "glass" else face
            self.assertEqual(variant["patch"]["artwork"]["shader"]["file"], f"shaders/{shader}.agsl")
            for plain in (True, False):
                held = {**variant["values"], "plain": plain}
                settings = [{**s, "default": held.get(s["id"], s["default"])} for s in self.settings.values()]
                player = resolved({"settings": settings, "player": self.skin["player"]})["player"]
                for key, screens in (("elements", portrait), ("landscape", landscape)):
                    self.assertEqual(page_warnings(player[key], screens), [], (face, key, plain))
                    for name, screen in screens.items():
                        with self.subTest(face=face, screen=name, plain=plain):
                            self.assertFalse(required - offered(player[key], screen))
                            parts = list(visible(player[key], screen))
                            covers = [e for e in parts if e["type"] == "artwork" or e.get("source") == "cover"]
                            self.assertEqual([e["type"] for e in covers], ["image" if plain else "artwork"])
                            actions = {e.get("action"): e for e in parts}
                            self.assertEqual(actions["best_part"]["when"], ["bestpart"])
                            self.assertEqual(actions["quality"]["when"], ["quality"])
                            self.assertIn("{qualityname}", [e.get("text") for e in walk_dicts(actions["quality"])])
                            # Best Part is optional and must not crowd out the Signal Path label.
                            for row in (e for e in parts if e["type"] == "row"):
                                direct = {child.get("action") for child in row["children"]}
                                self.assertFalse({"quality", "best_part"} <= direct)
                            self.assertEqual(any(e.get("text") == "{line}" for e in parts), face == "glass")

    def test_pages_fit_skin_nest_and_link_to_real_destinations(self):
        def count(items, depth=0):
            self.assertLessEqual(depth, 5)
            self.assertLessEqual(len(items), 64)
            return len(items) + sum(count(e["children"], depth + 1) for e in items if e.get("children"))

        player = self.skin["player"]
        for page in (player["elements"], player["landscape"], self.skin["miniPlayer"]["blocks"],
                     *(sheet["elements"] for sheet in self.skin["sheets"])):
            self.assertLessEqual(count(page), 200)
        links = {"sheet:" + s["id"] for s in self.skin["sheets"]} | {
            "page:" + p["id"] for p in self.skin["pages"] if "replace" not in p}
        for obj in walk_dicts(self.skin):
            action = obj.get("action", obj.get("go", ""))
            self.assertNotIn(action.replace("_", "").lower(), ("equalizer", "autoeq"))
            if action.startswith(("page:", "sheet:")):
                self.assertIn(action, links)
            if obj.get("type") == "tabs":
                self.assertTrue(self.settings[obj["setting"]]["choices"])

    def test_chrome_play_glyphs_are_legible_over_every_gradient_stop(self):
        player = self.skin["player"]
        for layout in (player["elements"], player["landscape"], self.skin["miniPlayer"]["blocks"]):
            buttons = [e for e in walk_dicts(layout) if e.get("action") == "play"]
            self.assertEqual(len(buttons), 1)
            button = buttons[0]
            self.assertCountEqual([e["when"] for e in button["children"]], ["paused", "playing"])
            for glyph in button["children"]:
                for stop in button["gradient"]:
                    self.assertGreaterEqual(contrast(rgb(glyph["color"]), rgb(stop)), 4.5)


class NeonDistrictSkinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(__file__).resolve().parent.parent / "skins" / "neon-district"
        cls.skin = json.loads((cls.folder / "skin.json").read_text(encoding="utf-8"))
        cls.settings = {s["id"]: s for s in cls.skin["settings"]}

    def with_values(self, **values):
        settings = [{**s, "default": values.get(s["id"], s["default"])} for s in self.settings.values()]
        return resolved({**self.skin, "settings": settings})

    def test_package_contains_referenced_programs_and_both_licensed_fonts(self):
        fonts = {"fonts/Gabarito-SemiBold.ttf": "papercut", "fonts/OFL-Gabarito.txt": "papercut",
                 "fonts/SpaceMono-Bold.ttf": "pop-cast", "fonts/OFL-SpaceMono.txt": "pop-cast"}
        self.assertEqual({o["font"] for o in walk_dicts(self.skin) if "font" in o},
                         {name for name in fonts if name.endswith(".ttf")})
        programs = {v for o in walk_dicts(self.skin) for v in o.values() if isinstance(v, str) and v.endswith(".agsl")}
        with tempfile.TemporaryDirectory() as tmp:
            entry = build_skin(self.folder, Path(tmp), "u", "r")
            with zipfile.ZipFile(Path(tmp, entry["download"].removeprefix("u/"))) as archive:
                self.assertCountEqual(archive.namelist(), ["skin.json", *fonts, *programs])
                for path, owner in fonts.items():
                    self.assertEqual(archive.read(path), (self.folder.parent / owner / path).read_bytes())
                for path in programs:
                    code = archive.read(path)
                    self.assertIn(b"half4 main(float2", code, path)
                    self.assertLessEqual(len(code), 64 * 1024, path)
                    self.assertNotIn(b"uniform shader content", code, path)

    def test_swatches_and_light_and_dark_control_contrast(self):
        swatches = {e["action"].split("=")[1]: e for e in walk_dicts(self.skin["sheets"])
                    if e.get("action", "").startswith("set:lights=")}
        choices = self.settings["lights"]["choices"]
        self.assertEqual(len(choices), 8)
        self.assertCountEqual(swatches, [c["id"] for c in choices])
        daylight = 0
        for choice in choices:
            with self.subTest(palette=choice["name"]):
                patch = choice["patch"]
                colors = patch["theme"]["colors"]
                paper, accent = rgb(colors["background"]), rgb(colors["accent"])
                light = contrast(paper, rgb("#000")) > contrast(paper, rgb("#fff"))
                daylight += light
                # The city programs use the same split to choose their lighting.
                self.assertEqual(light, sum(v * w for v, w in zip(accent, (0.23, 0.63, 0.14))) < 0.50)
                self.assertEqual(colors["accent"], "#" + choice["id"])
                self.assertEqual(swatches[choice["id"]]["color"], colors["background"])
                self.assertEqual(patch["player"]["background"]["color"], colors["background"])
                self.assertEqual(patch["player"]["accent"], colors["accent"])
                for surface in ("surface", "container", "background"):
                    for role in ("ink", "muted", "accent", "error"):
                        self.assertGreaterEqual(contrast(rgb(colors[role]), rgb(colors[surface])), 4.5, (role, surface))
                    self.assertGreaterEqual(contrast(rgb(colors["line"]), rgb(colors[surface])), 3, surface)
                self.assertGreaterEqual(contrast(rgb(colors["onAccent"]), accent), 4.5)
                skin = self.with_values(lights=choice["id"])
                for layout in (skin["player"]["elements"], skin["player"]["landscape"], skin["miniPlayer"]["blocks"]):
                    button, = [e for e in walk_dicts(layout) if e.get("action") == "play"]
                    self.assertEqual(button["color"], choice["id"])
                    for state in ("paused", "playing"):
                        glyph, = [g for g in button["children"] if state in g["when"] and False not in g["when"]]
                        self.assertGreaterEqual(contrast(rgb(glyph["color"]), accent), 4.5)
        self.assertEqual(daylight, 4)

    def test_districts_keep_one_sleeve_and_native_controls_on_every_layout(self):
        self.assertIsInstance(self.skin["players"], list)  # Required by SkinPlayers for variants of the main player.
        variants = self.skin["player"]["variants"]
        self.assertCountEqual([v["id"] for v in variants], ["tokyo", "skyline", "metro", "garden", "storm"])
        portrait = {**SCREENS, "compact": (320, 550, 1.3), "tablet": (800, 1220, 1.3)}
        landscape = {**SIDEWAYS, "compact landscape": (568, 280, 1.3), "wide tablet": (1280, 748, 1.3)}
        required = {"play", "next", "previous", "repeat", "shuffle", "like", "queue", "lyrics", "collapse", "menu",
                    "quality", "speed", "sleeptimer", "bestpart", "seekbar", "page:map", "sheet:ride", "set:poster"}
        for index, variant in enumerate(variants):
            held = variant["values"]
            self.assertLessEqual(held.keys(), self.settings.keys())
            self.assertEqual(held["stop"], str(index))
            self.assertEqual(held["zone"], variant["id"])
            self.assertEqual(held["scene"], f"shaders/{variant['id']}.agsl")
            for poster in (False, True):
                player = self.with_values(**held, poster=poster)["player"]
                for key, screens in (("elements", portrait), ("landscape", landscape)):
                    layout = player[key]
                    self.assertEqual(page_warnings(layout, screens), [], (variant["id"], key, poster))
                    for name, screen in screens.items():
                        with self.subTest(scene=variant["id"], screen=name, poster=poster):
                            self.assertFalse(required - offered(layout, screen))
                            items = list(visible(layout, screen))
                            covers = [e["type"] for e in items if e["type"] == "artwork" or e.get("source") == "cover"]
                            self.assertEqual(covers, ["image" if poster else "artwork"])
                            shaders = [e["shader"]["file"] for e in items if e["type"] == "shader"]
                            self.assertEqual(held["scene"] in shaders, not poster)
                            track, = [e for e in items if e["type"] == "stack" and any(c.get("seek") for c in e["children"])]
                            train, bar = track["children"]
                            self.assertEqual(train["shader"]["file"], "shaders/express.agsl")
                            self.assertEqual((bar["type"], bar["seek"]), ("progress", True))
                            actions = {e.get("action"): e for e in items}
                            self.assertEqual(actions["best_part"]["when"], ["bestpart"])
                            self.assertEqual(actions["quality"]["when"], ["quality"])
                            self.assertIn("{qualityname}", [e.get("text") for e in walk_dicts(actions["quality"])])

    def test_host_element_budgets_and_destinations(self):
        def count(items, depth=0):
            self.assertLessEqual(depth, 5)
            self.assertLessEqual(len(items), 64)
            return len(items) + sum(count(e["children"], depth + 1) for e in items if e.get("children"))

        player = self.skin["player"]
        for page in (player["elements"], player["landscape"], self.skin["miniPlayer"]["blocks"],
                     *(sheet["elements"] for sheet in self.skin["sheets"])):
            self.assertLessEqual(count(page), 200)
        links = {"sheet:" + s["id"] for s in self.skin["sheets"]} | {
            "page:" + p["id"] for p in self.skin["pages"] if "replace" not in p}
        for obj in walk_dicts(self.skin):
            action = obj.get("action", obj.get("go", ""))
            self.assertNotIn(action.replace("_", "").lower(), ("equalizer", "autoeq"))
            if action.startswith(("page:", "sheet:")):
                self.assertIn(action, links)
            if action.startswith("set:"):
                self.assertIn(action[4:].split("=")[0], self.settings)
            if obj.get("type") == "tabs":
                self.assertTrue(self.settings[obj["setting"]]["choices"])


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
