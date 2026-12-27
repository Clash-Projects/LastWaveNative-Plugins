#!/usr/bin/env python3
"""Checks every plugin, compiles skin code to dex and packs each plugin as a .lwp.

    python3 tools/build.py [--out dist] [--base-url URL] [--raw-url URL]

A .lwp is a zip of one plugin folder with its manifest at the root. The same input
always gives the same bytes, so a plugin's file and hash change only when it does.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMAT = 1
# What LastWave keeps from a skin zip; anything else would be dropped on import anyway.
KINDS = {"png", "jpg", "jpeg", "webp", "gif", "json", "ttf", "otf", "agsl", "ogg", "wav", "mp3", "mp4", "dex", "txt"}  # txt: font licences ride along; the app skips them on import
MAX_FILES = 300
MAX_FILE = 24 * 1024 * 1024
MAX_DEX = 8 * 1024 * 1024
MAX_LWP = 32 * 1024 * 1024
# Earlier versions of a skin that stay downloadable, so users can go back.
MAX_OLDER = 5
ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,47}$")
VERSION = re.compile(r"^\d+(\.\d+){0,3}$")
SOUND_ID = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")
MAX_SOUND = 256 * 1024
MAX_LOGO = 512 * 1024
MAX_SOUND_LWP = 2 * 1024 * 1024
LOGO = re.compile(r"^[A-Za-z0-9_-]{1,40}\.(png|webp|jpe?g)$")
# Only shown before a plugin is installed, so they stay out of the package.
MAX_SCREENSHOTS = 8
MAX_SCREENSHOT = 2 * 1024 * 1024
PICTURES = {".png", ".webp", ".jpg", ".jpeg"}
CODE_CLASS = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+$")
STAMP = (1980, 1, 1, 0, 0, 0)


class PluginError(Exception):
    pass


def sdk_tools():
    sdk = Path(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or "")
    jars = sorted(sdk.glob("platforms/android-*/android.jar"), key=lambda p: int(re.sub(r"\D", "", p.parent.name) or 0))
    d8s = sorted(sdk.glob("build-tools/*/d8"), key=lambda p: [int(x) for x in re.findall(r"\d+", p.parent.name)])
    if not jars or not d8s:
        raise PluginError("skin code needs the Android SDK: set ANDROID_HOME (platforms/android-*/android.jar and build-tools/*/d8)")
    return jars[-1], d8s[-1]


def build_dex(src: Path, out: Path):
    """javac + d8 of the skin's own sources; the API classes are compiled for linking only and left out."""
    android_jar, d8 = sdk_tools()
    sources = sorted(src.rglob("*.java"))
    if not sources:
        raise PluginError(f"{src} has no .java files")
    api = sorted((ROOT / "api").rglob("*.java"))
    with tempfile.TemporaryDirectory() as tmp:
        classes = Path(tmp, "classes")
        apis = Path(tmp, "api")
        subprocess.run(["javac", "--release", "8", "-nowarn", "-encoding", "UTF-8", "-cp", str(android_jar), "-d", str(apis), *map(str, api)], check=True)
        subprocess.run(["javac", "--release", "8", "-encoding", "UTF-8", "-cp", os.pathsep.join([str(android_jar), str(apis)]), "-d", str(classes), *map(str, sources)], check=True)
        compiled = [str(p) for p in sorted(classes.rglob("*.class"))]
        if any(Path(c).relative_to(classes).parts[:3] == ("com", "lastwave", "skin") for c in compiled):
            raise PluginError(f"{src}: code may not define classes in com.lastwave.skin")
        dexed = Path(tmp, "dex")
        dexed.mkdir()
        subprocess.run([str(d8), "--release", "--min-api", "27", "--lib", str(android_jar), "--classpath", str(apis), "--output", str(dexed), *compiled], check=True)
        dex = dexed / "classes.dex"
        if not dex.is_file():
            raise PluginError(f"{src}: d8 made no classes.dex")
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(dex, out)


def safe_rel(path: str) -> str:
    p = Path(path)
    if p.is_absolute() or ".." in p.parts or path.startswith(("/", "\\")):
        raise PluginError(f"path {path!r} leaves the plugin folder")
    return p.as_posix()


def check_skin(folder: Path, manifest: dict):
    plugin_id = manifest.get("id")
    if not isinstance(plugin_id, str) or not ID.match(plugin_id):
        raise PluginError("id must be lower-case letters, digits, '.', '-' or '_' (48 at most)")
    if plugin_id != folder.name:
        raise PluginError(f"id {plugin_id!r} must match its folder name {folder.name!r}")
    if not isinstance(manifest.get("name"), str) or not manifest["name"].strip():
        raise PluginError("skin.json has no name")
    if not isinstance(manifest.get("version"), str) or not VERSION.match(manifest["version"]):
        raise PluginError("version must be dotted numbers, like 1.0 or 2.3.1")
    if int(manifest.get("format", FORMAT)) > FORMAT:
        raise PluginError(f"format {manifest['format']} is newer than this repository builds ({FORMAT})")
    preview = manifest.get("preview")
    if preview is not None and not (folder / safe_rel(preview)).is_file():
        raise PluginError(f"preview {preview!r} is missing")
    # Shipped code is always built here from its sources, so what users run is what reviewers read.
    if any(folder.rglob("*.dex")):
        raise PluginError("commit code as .java under code/src; CI builds the .dex")
    code = manifest.get("code")
    src = folder / "code" / "src"
    if code is None:
        if src.exists():
            raise PluginError("code/src exists but skin.json has no \"code\"")
        return None
    if not isinstance(code, dict) or not isinstance(code.get("file"), str) or not code["file"].endswith(".dex"):
        raise PluginError("code.file must name a .dex inside the skin")
    if not isinstance(code.get("class"), str) or not CODE_CLASS.match(code["class"]):
        raise PluginError("code.class must be a full class name")
    if not src.is_dir():
        raise PluginError("skin.json has \"code\" but there is no code/src")
    return safe_rel(code["file"])


def screenshots(folder: Path, manifest: dict) -> list:
    names = manifest.get("screenshots", [])
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise PluginError("screenshots must be a list of pictures")
    if len(names) > MAX_SCREENSHOTS:
        raise PluginError(f"{len(names)} screenshots, {MAX_SCREENSHOTS} at most")
    for name in names:
        file = folder / safe_rel(name)
        if file.suffix.lower() not in PICTURES or not file.is_file():
            raise PluginError(f"screenshot {name!r} is missing, or not a .png, .webp or .jpg")
        if file.stat().st_size > MAX_SCREENSHOT:
            raise PluginError(f"screenshot {name!r} is over {MAX_SCREENSHOT} bytes")
    return [safe_rel(n) for n in names]


def pack(folder: Path, manifest_name: str, extra: dict, out: Path, skip=()):
    files = {}
    for p in sorted(folder.rglob("*")):
        rel = p.relative_to(folder)
        if p.is_symlink():
            raise PluginError(f"{rel} is a link")
        if not p.is_file() or rel.parts[:2] == ("code", "src"):
            continue
        if rel.as_posix() in skip:
            continue
        if any(part.startswith(".") for part in rel.parts) or rel.suffix.lower().lstrip(".") not in KINDS:
            continue
        files[rel.as_posix()] = p
    files.update(extra)
    if manifest_name not in files:
        raise PluginError(f"{manifest_name} is missing")
    if len(files) > MAX_FILES:
        raise PluginError(f"{len(files)} files, {MAX_FILES} at most")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            data = files[name].read_bytes()
            limit = MAX_DEX if name.endswith(".dex") else MAX_FILE
            if len(data) > limit:
                raise PluginError(f"{name} is {len(data)} bytes, {limit} at most")
            info = zipfile.ZipInfo(name, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    if out.stat().st_size > MAX_LWP:
        raise PluginError(f"{out.name} is over {MAX_LWP} bytes")


def shared_font_files(folder: Path, manifest: dict) -> dict:
    """Bundle an opted-in, repository-owned face and its licence without duplicating binaries."""
    font = manifest.get("sharedFont")
    if font is None:
        return {}
    # Only known pairs can be shared. A manifest never selects a path outside its skin.
    if font == "dm-mono":
        pairs = [("misprint", "DMMono-Medium.ttf", "OFL-DMMono.txt")]
    elif font == "familjen-grotesk":
        pairs = [("misprint", "FamiljenGrotesk-SemiBold.ttf", "OFL-FamiljenGrotesk.txt")]
    elif font == "gabarito-space-mono":
        pairs = [("papercut", "Gabarito-SemiBold.ttf", "OFL-Gabarito.txt"),
                 ("pop-cast", "SpaceMono-Bold.ttf", "OFL-SpaceMono.txt")]
    else:
        raise PluginError("unknown sharedFont")
    files = {}
    for owner, face, licence in pairs:
        source = folder.parent / owner / "fonts"
        for name in (face, licence):
            path = source / name
            dest = f"fonts/{name}"
            if source.parent.is_symlink() or source.is_symlink() or path.is_symlink() or not path.is_file():
                raise PluginError(f"missing shared font file: {name}")
            if (folder / dest).exists():
                raise PluginError(f"shared font would overwrite {dest}")
            files[dest] = path
    return files


def build_skin(folder: Path, out_dir: Path, base_url: str, raw_url: str):
    manifest = json.loads((folder / "skin.json").read_text(encoding="utf-8"))
    dex_path = check_skin(folder, manifest)
    shots = screenshots(folder, manifest)
    logo = manifest.get("logo")
    if logo is not None and (not isinstance(logo, str) or not LOGO.match(logo) or not (folder / logo).is_file()):
        raise PluginError("logo must name a .png, .webp or .jpg next to skin.json")
    extra = shared_font_files(folder, manifest)
    with tempfile.TemporaryDirectory() as tmp:
        if dex_path:
            dex = Path(tmp, "code.dex")
            build_dex(folder / "code" / "src", dex)
            extra[dex_path] = dex
        staged = Path(tmp, "plugin.lwp")
        pack(folder, "skin.json", extra, staged, {s for s in shots if s != manifest.get("preview")})
        digest = hashlib.sha256(staged.read_bytes()).hexdigest()
        name = f"{manifest['id']}-{manifest['version']}-{digest[:12]}.lwp"
        shutil.move(staged, out_dir / name)
    entry = {
        "id": manifest["id"],
        "name": manifest["name"].strip()[:48],
        "author": manifest.get("author"),
        "version": manifest["version"],
        "description": manifest.get("description"),
        "preview": f"{raw_url}/skins/{folder.name}/{manifest['preview']}" if manifest.get("preview") else None,
        "logo": f"{raw_url}/skins/{folder.name}/{logo}" if logo else None,
        "images": [f"{raw_url}/skins/{folder.name}/{s}" for s in shots] or None,
        "download": f"{base_url}/{name}",
        "sha256": digest,
        "size": (out_dir / name).stat().st_size,
        "format": int(manifest.get("format", FORMAT)),
        "code": dex_path is not None,
    }
    return {k: v for k, v in entry.items() if v is not None}


def build_sound(folder: Path, out_dir: Path, base_url: str, raw_url: str):
    """The app reads sound.json strictly; this only checks what the list and the package need."""
    data = (folder / "sound.json").read_bytes()
    if len(data) > MAX_SOUND:
        raise PluginError(f"sound.json is {len(data)} bytes, {MAX_SOUND} at most")
    manifest = json.loads(data.decode("utf-8"))
    if not isinstance(manifest, dict):
        raise PluginError("sound.json is not a JSON object")
    sound_id = manifest.get("id")
    if not isinstance(sound_id, str) or not SOUND_ID.match(sound_id):
        raise PluginError("id must be lower-case letters, digits, '-' or '_', starting with a letter (32 at most)")
    if sound_id != folder.name:
        raise PluginError(f"id {sound_id!r} must match its folder name {folder.name!r}")
    if not isinstance(manifest.get("name"), str) or not manifest["name"].strip():
        raise PluginError("sound.json has no name")
    if not isinstance(manifest.get("version"), str) or not VERSION.match(manifest["version"]):
        raise PluginError("version must be dotted numbers, like 1.0 or 2.3.1")
    if int(manifest.get("format", FORMAT)) > FORMAT:
        raise PluginError(f"format {manifest['format']} is newer than this repository builds ({FORMAT})")
    if not any(manifest.get(part) for part in ("blocks", "crossfade", "automix")):
        raise PluginError("it needs blocks, crossfade or automix")
    logo = manifest.get("logo")
    if not isinstance(logo, str) or not LOGO.match(logo):
        raise PluginError("a sound module needs a logo: name a .png, .webp or .jpg next to sound.json")
    if not (folder / logo).is_file():
        raise PluginError(f"logo {logo!r} is missing")
    if (folder / logo).stat().st_size > MAX_LOGO:
        raise PluginError(f"logo is over {MAX_LOGO} bytes")
    shots = screenshots(folder, manifest)
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp, "plugin.lwp")
        pack(folder, "sound.json", {}, staged, set(shots) - {logo})
        size = staged.stat().st_size
        if size > MAX_SOUND_LWP:
            raise PluginError(f"the package is {size} bytes, {MAX_SOUND_LWP} at most")
        digest = hashlib.sha256(staged.read_bytes()).hexdigest()
        name = f"sound-{sound_id}-{manifest['version']}-{digest[:12]}.lwp"
        shutil.move(staged, out_dir / name)
    entry = {
        "id": sound_id,
        "name": manifest["name"].strip()[:48],
        "author": manifest.get("author"),
        "version": manifest["version"],
        "description": manifest.get("about"),
        "preview": f"{raw_url}/sounds/{folder.name}/{logo}",
        "images": [f"{raw_url}/sounds/{folder.name}/{s}" for s in shots] or None,
        "download": f"{base_url}/{name}",
        "sha256": digest,
        "size": size,
        "format": int(manifest.get("format", FORMAT)),
    }
    return {k: v for k, v in entry.items() if v is not None}


def older_versions(entry: dict, published: dict) -> list:
    """What was published before [entry], newest first. The same version packed again replaces itself."""
    if not published:
        return []
    last = {k: published[k] for k in ("version", "download", "sha256", "size", "format")}
    return [v for v in [last, *published.get("versions", [])] if v["version"] != entry["version"]][:MAX_OLDER]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist")
    ap.add_argument("--base-url", default="https://github.com/Clash-Projects/LastWaveNative-Plugins/releases/download/lwp")
    ap.add_argument("--raw-url", default="https://raw.githubusercontent.com/Clash-Projects/LastWaveNative-Plugins/main")
    args = ap.parse_args()
    out_dir = Path(args.out).resolve()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    base_url, raw_url = args.base_url.rstrip("/"), args.raw_url.rstrip("/")
    failures = []

    # Two lists, because a LastWave from before sound modules reads everything in index.json as a skin.
    def build_all(kind, manifest_name, index_name, build):
        index = ROOT / index_name
        published = {e["id"]: e for e in json.loads(index.read_text(encoding="utf-8"))} if index.is_file() else {}
        entries = []
        for folder in sorted(p for p in (ROOT / kind).iterdir() if p.is_dir()):
            try:
                if not (folder / manifest_name).is_file():
                    raise PluginError(f"no {manifest_name}")
                entry = build(folder)
                older = older_versions(entry, published.get(entry["id"]))
                entries.append({**entry, "versions": older} if older else entry)
                print(f"ok   {kind}/{folder.name}")
            except (PluginError, ValueError, subprocess.CalledProcessError) as e:
                failures.append(folder.name)
                print(f"FAIL {kind}/{folder.name}: {e}", file=sys.stderr)
        (out_dir / index_name).write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    build_all("skins", "skin.json", "index.json", lambda folder: build_skin(folder, out_dir, base_url, raw_url))
    build_all("sounds", "sound.json", "sounds.json", lambda folder: build_sound(folder, out_dir, base_url, raw_url))
    if failures:
        sys.exit(f"{len(failures)} plugin(s) failed: {', '.join(failures)}")


if __name__ == "__main__":
    main()
