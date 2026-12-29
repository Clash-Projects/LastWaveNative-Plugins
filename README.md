# LastWave Native Plugins

Skins, sound modules and other plugins for **LastWave Native** (Android), built and published by CI.

Every plugin ships as a **`.lwp`** file: a zip of the plugin's folder with its manifest
at the root. Install one from **Settings → Skins** in the app (the online
section lists everything in this repository), or download a `.lwp` from the
[`lwp` release](../../releases/tag/lwp) and import it.

A sound module is a `.lwp` with `sound.json` and its logo inside, installed from **Settings → Sound modules**.

> **Important — Theme safety rules**
>
> 1. **Never remove any Now Playing component.** Themes may restyle or rearrange Now Playing, but must keep every core control and dialog reachable (including the `"quality"` badge → Signal Path pane and `"action": "speed"` → unified audio controls tray instead of direct `"equalizer"` / `"auto_eq"`).
> 2. **Keep themes future-proof — change Now Playing and styling, not app data pages.** Prefer theming `theme` colors/fonts/shapes, chrome, sounds, shaders, mini player, and Now Playing (plus optional `home`) instead of replacing `library`, `album`, `artist`, `playlist`, or `search`. Pages owned by the app automatically inherit every new feature (filters, saved albums, followed artists).
> 3. **Keep actions and new sources host-owned & backward-compatible.** If a skin must replace `album`/`artist`, always use `header`/`artist` blocks (so save/follow buttons come from the app). When using newer sources like `source: "library"` on `albums`/`artists`, keep `source: "top"` alongside them so older app builds never drop the shelf.
>
> - **AI agents / theme builders:** read [forwifecoders.md](forwifecoders.md) before creating or editing a theme.
> - **Engineers / architecture:** read [forpirocoders.md](forpirocoders.md).

## Layout

| Path | What it holds |
|---|---|
| `skins/<id>/` | one skin: `skin.json`, its pictures, fonts, shaders and sounds, and optional `code/src/**/*.java` |
| `sounds/<id>/` | one sound module: `sound.json` and `logo.png`, see [docs/sounds.md](docs/sounds.md) |
| `api/` | the `com.lastwave.skin.api` classes skin code compiles against (LastWave supplies them at run time) |
| `docs/` | the full skin format: start at [docs/skins.md](docs/skins.md) |
| `tools/build.py` | checks, compiles and packs every plugin |
| `index.json`, `sounds.json` | the lists of skins and sound modules the app reads; written by CI, never by hand |

## How CI builds a plugin

On every pull request and push, `tools/build.py`:

1. checks `skin.json` (id matches the folder, `name`, dotted `version`, `format`, preview present, paths stay inside the folder);
2. compiles `code/src` with `javac` and `d8` into the `.dex` named by `code.file`. Committed `.dex` files are refused:
   the code users run is always built here from the source reviewers read;
3. packs the folder into `<id>-<version>-<hash>.lwp` with fixed timestamps, so unchanged plugins give the same bytes;
4. writes `index.json` with each file's size and SHA-256. Up to five earlier versions of each skin stay listed under
   `versions`, and in the release, so users can go back.

On `main`, new `.lwp` files are uploaded to the `lwp` release and `index.json` is committed. A published file
never changes, so the app's size and hash checks always match.

## Adding a skin

1. Make the skin (write its `skin.json` by hand; see [docs/skins.md](docs/skins.md)).
2. Put it in `skins/<id>/`, where `<id>` is its `id`: lower-case letters, digits, `.`, `-`, `_`.
   Give it a `version` and a `preview` picture (a 9:16 screenshot works well).
3. If it has code, put the `.java` sources under `skins/<id>/code/src/` and set `code.file` and `code.class`
   (see [docs/skins/code.md](docs/skins/code.md)). Don't commit the `.dex`.
4. Open a pull request. CI must pass. Raise `version` with every update.

Only use pictures, fonts and sounds you made or may share. Reviewers check that the skin installs, looks like its
preview, and that any code does only what the skin says.

## Adding a sound module

Put `sound.json` and its logo in `sounds/<id>/` and open a pull request; the whole format is in [docs/sounds.md](docs/sounds.md).
Install it in the app first: the app checks it far more closely than CI does.

## Your own repo

People can add any public GitHub repo in the app: **+ → From a GitHub link**, on the Skins or the Sound modules page.

- A repo built like this one, with `index.json` or `sounds.json` at its root, joins the online list and its plugins get updates.
  Fork this repo and pass your own addresses to `tools/build.py` with `--base-url` and `--raw-url`.
- Otherwise the app takes the `.lwp` from the newest release, or the repo itself when `skin.json` or `sound.json` is at its root.
- A link to a folder, a release or a `.lwp` file works too. These get no updates; add the link again for a new version.

> **Guides:** [forwifecoders.md](forwifecoders.md) (theme & sound module instructions for AI agents) · [forpirocoders.md](forpirocoders.md) (architecture across both repos)

## Building locally

```sh
python3 tools/build.py --out dist      # skin code also needs a JDK and ANDROID_HOME
```
