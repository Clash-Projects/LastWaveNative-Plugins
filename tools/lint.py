#!/usr/bin/env python3
"""Points out what tends to go wrong in a skin's Now Playing page. It only warns: it never fails a build.

    python3 tools/lint.py [skins-folder]

It estimates sizes from skin.json without drawing anything, so a warning is a place to look at, not a verdict.
"""
import json
import re
import struct
import sys
from pathlib import Path

# Width, height (without the system bars) and font scale of the phones a page is tried on.
SCREENS = {"small phone": (360, 592, 1.0), "small phone, large text": (360, 592, 1.3), "usual phone": (411, 843, 1.0)}
SIDEWAYS = {"phone on its side": (740, 336, 1.0)}
TOKENS = {"title": "A song with a name", "artist": "Some artist", "album": "Some album", "time": "3:45", "left": "3:45",
          "duration": "3:45", "index": "12", "count": "120", "date": "Dec 23, 2026", "clock": "12:45"}
FLOWS = {"row", "column", "scroll", "stack", "box"}
# Lies under other things on purpose.
BACKDROPS = {"box", "stack", "image", "shader", "vector", "shape", "surface", "blur", "spacer"}
# What something that shrinks still needs to be worth showing.
SMALLEST = 72


def resolved(skin):
    """The manifest with every `$setting` at its default."""
    defaults = {s["id"]: s.get("default") for s in walk_dicts(skin.get("settings", [])) if isinstance(s.get("id"), str)}

    def holds(condition):
        """A condition on a setting becomes true or false; one on the player stays as written."""
        match = re.fullmatch(r"(!?)\s*\$([\w-]+)\s*(?:(!?=)\s*(.*))?", str(condition).strip())
        if not match or match[2] not in defaults:
            return condition
        now, off, sign = defaults[match[2]], match[1] == "!", match[3]
        now = str(now).lower() if isinstance(now, bool) else str("" if now is None else now)
        same = now.lower() == match[4].strip().lower() if sign else now not in ("", "0", "false")
        return same != (off != (sign == "!="))

    def fill(value):
        if isinstance(value, dict):
            return {k: [holds(c) for c in (v if isinstance(v, list) else [v])] if k == "when" else fill(v) for k, v in value.items()}
        if isinstance(value, list):
            return [fill(v) for v in value]
        if isinstance(value, str) and value.startswith("$") and value[1:] in defaults:
            return defaults[value[1:]]
        return value

    return {k: v if k == "settings" else fill(v) for k, v in skin.items()}


def walk_dicts(value):
    if isinstance(value, dict):
        yield value
        for v in value.values():
            yield from walk_dicts(v)
    elif isinstance(value, list):
        for v in value:
            yield from walk_dicts(v)


def num(e, key, default=None):
    v = e.get(key)
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else default


def children(e, screen):
    found = e.get("children")
    return [c for c in found if isinstance(c, dict) and shown(c, screen)] if isinstance(found, list) else []


def shown(e, screen):
    """Whether it is there with every setting at its default; of two that take turns on the player's state, the one without `!`."""
    when = e.get("when")
    conditions = [when] if isinstance(when, (str, bool)) else when or []
    sideways = screen[0] > screen[1]
    return all(c if isinstance(c, bool) else c.strip().lower() not in (("!landscape",) if sideways else ("landscape",))
               and (not c.strip().startswith("!") or "landscape" in c.lower()) for c in conditions if isinstance(c, (str, bool)))


def size(e, screen):
    """About how many dp wide and high an element is."""
    page_w, page_h, font = screen
    kind, text_size = str(e.get("type")), num(e, "textSize", 16)
    w = num(e, "width")
    h = num(e, "height")
    w = None if w is None else w * page_w
    h = None if h is None else h * page_h
    kids = [size(c, screen) for c in children(e, screen)]
    if w is not None and kids:
        # Nothing inside gets wider than its container, and a square or a picture gets lower with it.
        kids = [(w, k[1] * w / k[0]) if k[0] > w and c.get("type") in ("artwork", "image", "vector") else (min(k[0], w), k[1])
                for c, k in zip(children(e, screen), kids)] if kind != "row" else kids
    # A weight takes what is left over, however large the child would like to be.
    along = {"row": 0, "column": 1}.get(kind)
    if along is not None:
        kids = [tuple(0 if "weight" in c and i == along else v for i, v in enumerate(k)) for c, k in zip(children(e, screen), kids)]
    pad = 2 * num(e, "padding", 0)
    if kind in ("text", "time"):
        text = re.sub(r"\{([^}]*)\}", lambda m: TOKENS.get(m[1], "text"), str(e.get("text", "3:45")))
        auto = min(len(text) * text_size * (0.52 + num(e, "spacing", 0)) * font, page_w), text_size * 1.25 * font
    elif kind == "button":
        side = max(num(e, "size", 48), 48)
        auto = side, side
    elif kind in ("image", "vector", "shape") and h is None:
        auto = w or 0, (w or 0) / num(e, "aspect", 1)
    elif kind in ("artwork", "surface"):
        side = min(w or 0.86 * page_w, num(e, "maxWidth", 9999))
        auto = side, SMALLEST if e.get("shrink") else side
    elif kind == "seekbar":
        auto = 0.88 * page_w, 48
    elif kind in ("controls", "actions", "topbar"):
        auto = 0.88 * page_w, 72 if kind == "controls" else 48
    elif kind in ("info", "title"):
        auto = 0.88 * page_w, 60 * font
    elif kind == "visualizer":
        auto = 0.88 * page_w, num(e, "drawn", 72)
    elif kind == "progress":
        auto = 0, 48 if e.get("seek") else 8
    elif kind == "row":
        gaps = num(e, "gap", 0) * max(len(kids) - 1, 0)
        auto = sum(k[0] for k in kids) + gaps + pad, max((k[1] for k in kids), default=0) + pad
    elif kind == "column":
        gaps = num(e, "gap", 0) * max(len(kids) - 1, 0)
        auto = max((k[0] for k in kids), default=0) + pad, sum(k[1] for k in kids) + gaps + pad
    elif kids:
        auto = max(k[0] for k in kids) + pad, max(k[1] for k in kids) + pad
    else:
        auto = 0, 0
    if e.get("shrink"):
        h = None if h is None else min(h, SMALLEST)
        if kind in ("stack", "box") and kids:
            auto = auto[0], min(auto[1], SMALLEST)
    low_w, low_h = num(e, "minWidth", 0), num(e, "minHeight", 0)
    high_w, high_h = num(e, "maxWidth", 9999), num(e, "maxHeight", 9999)
    return min(max(auto[0] if w is None else w, low_w), high_w), min(max(auto[1] if h is None else h, low_h), high_h)


def visible(elements, screen):
    for e in elements:
        if isinstance(e, dict) and shown(e, screen):
            yield e
            yield from visible(children(e, screen), screen)


def name(e):
    label = e.get("text") or e.get("action")
    return f"{e.get('type')} \"{label}\"" if isinstance(label, str) and label else str(e.get("type"))


def always_there(e):
    return not (any(e.get(k) for k in ("group", "hidden", "states", "animate")) or any(isinstance(c, str) and "landscape" not in c for c in e.get("when") or []))


def page_warnings(elements, screens):
    """One line for each thing, naming the first screen it goes wrong on."""
    found = {}
    elements = [e for e in elements if isinstance(e, dict)]
    for where, screen in screens.items():
        page_w, page_h, _ = screen
        placed = []
        for e in (e for e in elements if shown(e, screen) and always_there(e)):
            w, h = size(e, screen)
            x, y = num(e, "x", 0.5) * page_w, num(e, "y", 0.5) * page_h
            # A container as tall as the page is its frame, with gaps left for what lies in front.
            if e.get("type") not in BACKDROPS and 0 < h < 0.9 * page_h:
                placed.append((e, (x - w / 2, y - h / 2, x + w / 2, y + h / 2)))
        for i, (e, a) in enumerate(placed):
            if a[1] < -4 or a[3] > page_h + 4:
                found.setdefault(f"{name(e)} runs off the page", where)
            for other, b in placed[i + 1:]:
                if min(a[2], b[2]) - max(a[0], b[0]) > 4 and min(a[3], b[3]) - max(a[1], b[1]) > 4:
                    found.setdefault(f"{name(e)} and {name(other)} overlap", where)
        for e in visible(elements, screen):
            if e.get("type") == "column" and num(e, "height") and "weight" not in e and children(e, screen):
                needs = size({**e, "height": None}, screen)[1]
                if needs > e["height"] * page_h + 2:
                    found.setdefault(f"a column needs about {needs:.0f} dp and has {e['height'] * page_h:.0f}: its last parts vanish", where)
    return [f"{what} ({where})" for what, where in found.items()]


def rgb(value):
    if not isinstance(value, str) or not re.fullmatch(r"#([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})", value):
        return None
    digits = value[1:]
    digits = "".join(c * 2 for c in digits) if len(digits) == 3 else digits[-6:]
    return [int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def contrast(a, b):
    def light(color):
        r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in color)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    high, low = sorted((light(a), light(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def color_warnings(what, ink, papers, least):
    ink = rgb(ink)
    for paper in filter(None, map(rgb, papers)):
        if ink and contrast(ink, paper) < least:
            return [f"{what} is hard to read: contrast {contrast(ink, paper):.1f}, {least} or more reads well"]
    return []


def player_warnings(player):
    pages = player.get("pages") or ([player["elements"]] if player.get("elements") else [])
    pages = [p for p in pages if isinstance(p, list)] if player.get("free") is not False else []
    bars = player.get("visualizer")
    for e in walk_dicts([pages, player.get("landscape")]):
        if e.get("type") == "visualizer":
            e["drawn"] = num(bars, "height", 72) if isinstance(bars, dict) else 72
    warnings = []
    for page in pages:
        warnings += page_warnings(page, SCREENS)
    side = player.get("landscape")
    if side is None and '"landscape"' in json.dumps(pages):
        side = {"pages": pages}
    sides = [side] if isinstance(side, list) else (side.get("pages") or [side.get("elements")]) if isinstance(side, dict) else []
    sides = [p for p in sides if isinstance(p, list)]
    for page in sides:
        warnings += page_warnings(page, SIDEWAYS)
    for label, group in (("", pages), (" on its side", sides)):
        if not group:
            continue
        # Actions also sit in menus and motion, so every object counts, and bare names in a menu's list.
        words = set(re.findall(r'"([a-z_]+)"', json.dumps(group).lower()))
        if not words & {"play", "controls"}:
            warnings.append(f"no play button{label}")
        if not words & {"collapse", "topbar"}:
            warnings.append(f"no close button{label}; only a swipe down closes the player")
        if not words & {"lyrics", "topbar", "actions", "bottombar", "applyrics"}:
            warnings.append(f"no way to the lyrics{label}; only a swipe up opens them")
    back = player.get("background")
    if isinstance(back, dict) and back.get("type") in ("color", "gradient"):
        papers = [back.get("color")] if back["type"] == "color" else back.get("colors") or []
        warnings += color_warnings("the player's foreground", player.get("foreground"), papers, 4.5)
        warnings += color_warnings("the player's accent", player.get("accent"), papers, 3)
    return warnings


def theme_warnings(skin):
    theme = skin.get("theme")
    colors = theme.get("colors") if isinstance(theme, dict) else None
    if not isinstance(colors, dict):
        return ["no theme colours: the app around the player keeps LastWave's own"] if skin.get("player") else []
    warnings = []
    for mode in ("dark", "light"):
        own = colors.get(mode)
        one = {**colors, **own} if isinstance(own, dict) else colors
        papers = [one.get(k) for k in ("background", "surface", "container")]
        warnings += color_warnings(f"{mode} ink", one.get("ink"), papers, 4.5)
        warnings += color_warnings(f"{mode} muted text", one.get("muted"), papers, 3)
        warnings += color_warnings(f"{mode} text on the accent", one.get("onAccent"), [one.get("accent")], 3)
    return warnings


def setting_warnings(skin):
    """The app holds a slider between -1000000 and 1000000; a packed colour like 0xRRGGBB is cut to one flat teal."""
    return [f"slider {s.get('id')} goes past 1000000, where the app cuts it off" for s in skin.get("settings") or []
            if isinstance(s, dict) and s.get("type") == "slider" and any(abs(num(s, k, 0)) > 1e6 for k in ("min", "max", "default"))]


def shader_warnings(folder):
    """A shader over a cover also runs outside it, and paints the whole page unless it stops at its own edge."""
    texts = {f.name: f.read_text(encoding="utf-8") for f in sorted(folder.glob("**/*.agsl"))}
    return [f"{name} reads `content` but does not stop at `resolution`: it can paint over the whole page" for name, text in texts.items()
            if re.search(r"uniform\s+shader\s+content", text) and not re.search(r">\s*resolution\.x", text)]


def app_page_warnings(skin):
    warnings = []
    for page in skin.get("pages") or []:
        for block in walk_dicts(page):
            if block.get("type") == "nowplaying":
                warnings.append(f"page {page.get('id')} has a nowplaying card: the mini player already shows the song below it")
            warnings += color_warnings(f"page {page.get('id')}: a {block.get('type')}", block.get("color"), [block.get("background")], 4.5)
    return warnings


def aspect(file):
    """Width over height of a PNG; 1 for anything else."""
    try:
        with open(file, "rb") as f:
            head = f.read(24)
        return struct.unpack(">II", head[16:24])[0] / struct.unpack(">II", head[16:24])[1] if head[1:4] == b"PNG" else 1
    except (OSError, ZeroDivisionError):
        return 1


def lint(skin, folder=Path(".")):
    """Every sub-style is looked at with the settings it holds, since most of them bring their own colours."""
    found = setting_warnings(skin)
    players = [p for p in (skin.get("player"), *(skin.get("players") or [])) if isinstance(p, dict)]
    looks = {json.dumps(v["values"], sort_keys=True): v for p in players for v in p.get("variants") or [] if isinstance(v.get("values"), dict)}
    for look in list(looks.values()) or [{}]:
        held = {k.lower(): v for k, v in look.get("values", {}).items()}
        settings = [{**s, "default": held.get(s.get("id"), s.get("default"))} for s in skin.get("settings") or []]
        label = f"{look.get('name') or look.get('id')}: " if len(looks) > 1 else ""
        found += [label + w for w in lint_look({**skin, "settings": settings}, folder)]
    return list(dict.fromkeys(found))


def lint_look(skin, folder):
    skin = resolved(skin)
    for e in walk_dicts(skin):
        if e.get("type") == "image" and isinstance(e.get("image"), str):
            e["aspect"] = aspect(folder / e["image"])
        elif e.get("type") == "vector":
            box = [float(n) for n in re.findall(r"-?[\d.]+", str(e.get("viewBox", "")))]
            e["aspect"] = box[2] / box[3] if len(box) == 4 and box[2] > 0 and box[3] > 0 else 1
    found = theme_warnings(skin) + app_page_warnings(skin)
    players = [skin.get("player"), *(skin.get("players") or [])]
    for player in players:
        if isinstance(player, dict) and player.get("enabled") is not False:
            label = f"{player.get('name') or player.get('id')}: " if len(players) > 1 else ""
            found += [label + w for w in player_warnings(player)]
    return list(dict.fromkeys(found))


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "skins"
    for path in sorted(root.glob("*/skin.json")):
        try:
            found = lint(json.loads(path.read_text(encoding="utf-8")), path.parent) + shader_warnings(path.parent)
        except Exception as e:  # build.py is what rejects a broken manifest
            found = [f"could not be checked: {e}"]
        for warning in found:
            print(f"::warning file=skins/{path.parent.name}/skin.json::{warning}")
        print(f"{path.parent.name}: {len(found)} warning(s)")


if __name__ == "__main__":
    main()
