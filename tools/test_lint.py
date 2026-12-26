import tempfile
import unittest
from pathlib import Path

from lint import lint, shader_warnings


def skin(elements, **player):
    colors = {"background": "#000000", "ink": "#FFFFFF"}
    return {"theme": {"colors": colors}, "player": {"elements": elements, **player}}


TOP = {"type": "topbar", "y": 0.05}
PLAY = {"type": "controls", "y": 0.92}


class LintTest(unittest.TestCase):
    def test_a_sound_page_is_quiet(self):
        self.assertEqual(lint(skin([TOP, {"type": "artwork", "y": 0.4, "width": 0.7}, PLAY])), [])

    def test_overlap_and_missing_buttons(self):
        found = lint(skin([{"type": "text", "text": "one", "y": 0.5}, {"type": "text", "text": "two", "y": 0.51}]))
        self.assertTrue(any("overlap" in w for w in found))
        self.assertTrue(any("no play button" in w for w in found))
        self.assertTrue(any("no close button" in w for w in found))

    def test_a_shrinking_cover_makes_room(self):
        def column(**cover):
            return {"type": "column", "height": 0.97, "children": [
                {"type": "topbar"}, {"type": "artwork", "width": 0.9, **cover},
                {"type": "box", "width": 0.9, "height": 0.3}, {"type": "controls"}]}
        self.assertTrue(any("vanish" in w for w in lint(skin([column()]))))
        self.assertEqual(lint(skin([column(shrink=True)])), [])

    def test_weights_and_hidden_parts_take_no_room(self):
        page = skin([{"type": "column", "height": 0.97, "children": [
            {"type": "topbar"}, {"type": "lyrics", "weight": 1, "height": 1},
            {"type": "box", "height": 0.8, "when": "$big=1"}, {"type": "box", "height": 0.6, "when": "landscape"},
            {"type": "box", "height": 0.8, "when": "!playing"}, {"type": "controls"}]}])
        page["settings"] = [{"id": "big", "default": False}]
        self.assertEqual(lint(page), [])

    def test_a_stacked_cover_counts_its_pictures(self):
        def page(**cover):
            stack = {"type": "stack", "children": [{"type": "vector", "viewBox": "0 0 1 2", "width": 0.8}], **cover}
            return skin([{"type": "column", "height": 0.97, "children": [{"type": "topbar"}, stack, {"type": "controls"}]}])
        self.assertTrue(any("vanish" in w for w in lint(page())))
        self.assertEqual(lint(page(shrink=True)), [])

    def test_contrast_reads_settings(self):
        page = skin([TOP, PLAY], foreground="$ink", background={"type": "color", "color": "#000"})
        page["settings"] = [{"id": "ink", "default": "#222222"}]
        self.assertTrue(any("foreground" in w for w in lint(page)))

    def test_sliders_past_the_apps_limit(self):
        page = skin([TOP, PLAY])
        page["settings"] = [{"id": "ink", "type": "slider", "max": 16777215}, {"id": "dots", "type": "slider", "max": 999999}]
        self.assertEqual(len(lint(page)), 1)

    def test_a_cover_shader_stops_at_its_edge(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, "print.agsl")
            file.write_text("uniform shader content;\nhalf4 main(float2 p) { return content.eval(p); }")
            self.assertEqual(len(shader_warnings(Path(folder))), 1)
            file.write_text("uniform shader content;\nhalf4 main(float2 p) { if (p.x > resolution.x) return half4(0.0); return content.eval(p); }")
            self.assertEqual(shader_warnings(Path(folder)), [])

    def test_app_pages(self):
        page = skin([TOP, PLAY])
        page["pages"] = [{"id": "home", "blocks": [{"type": "nowplaying"}, {"type": "search", "color": "#111", "background": "#222"}]}]
        self.assertEqual(len(lint(page)), 2)

    def test_every_sub_style_is_read(self):
        page = skin([TOP, PLAY], foreground="$ink", background={"type": "color", "color": "#000"},
                    variants=[{"id": "a", "values": {"ink": "#FFFFFF"}}, {"id": "b", "values": {"ink": "#222222"}}])
        page["settings"] = [{"id": "ink", "default": "#FFFFFF"}]
        self.assertTrue(any(w.startswith("b: ") for w in lint(page)))


if __name__ == "__main__":
    unittest.main()
