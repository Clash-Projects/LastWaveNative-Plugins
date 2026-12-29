# For Vibe Coders & AI Agents (`forwifecoders.md`)

Everything an AI agent or creator needs to make ambitious, polished, zero-bug **themes (skins)** and **sound modules** in `LastWaveNative-Plugins` — **without breaking a single app feature**.

> **NON-NEGOTIABLE RULES — SAFE-PROOF EVERY THEME**
>
> 1. **Never remove any Now Playing component.** You can completely reimagine the layout, art direction, shaders, animations, fonts, sounds, and custom sheets, but every player's first page (portrait **and** landscape, across all `players[]`, `variants[]`, and `settings[].choices[].patch`) must keep every core control reachable and working.
> 2. **Customize Now Playing and styling — do NOT replace app data pages.** Do not replace `library`, `album`, `artist`, `playlist`, or `search` unless a theme genuinely requires a custom layout. Themes that only style `theme`, chrome, mini player, sounds, shaders, and Now Playing (plus optional `home`, like `kurogane` / `sanguine` / `pixel-paws`) automatically inherit every future app feature without breaking.
> 3. **Always keep actions host-owned & sources backward-compatible.** If a page does replace `album`/`artist`, always render `header`/`artist` blocks so follow/unfollow and save/unsave come from the app automatically. When adding newer optional sources (such as `source: "library"` on `albums`/`artists`), keep `source: "top"` alongside them because older app builds silently drop unknown `source` values.

---

## 1. Non-negotiable Now Playing checklist

Keep **every** row below on page 0 (portrait **and** landscape):

| Component | Required action / block | Notes |
|---|---|---|
| Play / Pause | `play` (or `controls`) | |
| Previous / Next | `previous`, `next` (or `controls`) | |
| Seekbar | `seekbar`, or `progress` with `"seek": true` | |
| Shuffle & Repeat | `shuffle`, `repeat` (or `actions`) | |
| Like | `like` (or `actions`) | |
| Lyrics | `lyrics` (or `topbar`, `actions`, `bottombar`, `applyrics`) | |
| Queue | `queue` (or `topbar`, `bottombar`, `appqueue`) | |
| Close / Collapse | `collapse` (or `topbar`) | Swipe down also works, but always keep a button |
| Song menu | `menu` | Opens LastWave's full track context menu |
| Best part | `"action": "best_part", "when": "bestpart"` | Auto-hides when a track has no detected best part |
| Quality badge → Signal Path | `"action": "quality", "when": "quality"` with `{quality}` (or `{qualityname}` / `{qualityformat}`) | Opens Fidelity / Signal Path sheet (codec, route, direct output, bit-perfect, glitches, underruns) |
| Unified audio controls tray | `"action": "speed"` | Opens the **same** `AudioControlsSheet` as the default player (in-app volume, slowed/speed, pitch, reverb, plus Equalizer & Auto EQ below, and Music Haptics when enabled). **Never** wire primary buttons/tiles to `"equalizer"`, `"auto_eq"`, or `"autoEq"`. |

### Exact copy-paste snippets for the two easiest-to-miss controls

**Quality badge (opens Signal Path):**
```json
{
  "type": "stack",
  "minHeight": 48,
  "action": "quality",
  "when": "quality",
  "children": [
    {
      "type": "stack",
      "padding": 6,
      "corner": 8,
      "borderWidth": 1.5,
      "borderColor": "$ink",
      "children": [
        { "type": "text", "text": "{quality}", "textSize": 12, "color": "$ink" }
      ]
    }
  ]
}
```
Use `{qualityname}` (`Hi-Res Lossless`) or `{qualityformat}` (`24/96kHz`) in tight rows. Always keep `"when": "quality"` so older app builds cleanly hide a badge they cannot fill.

**Unified audio controls tray button (NEVER use direct `equalizer` / `auto_eq` / `autoEq`):**
```json
{
  "type": "stack",
  "minHeight": 48,
  "action": "speed",
  "padding": 8,
  "corner": 12,
  "children": [
    { "type": "text", "text": "Sound", "textSize": 12 }
  ]
}
```
- Action names ignore case, `_`, and `-` (`autoEq` == `auto_eq`).
- Do **not** add separate `EQ` + `AutoEQ` + `Speed` buttons in a sheet or player bar — one `"action": "speed"` button opens the full unified tray with all of them.
- If you want a live speed readout too, `{speed}x` can also use `"action": "speed"`.

---

## 2. How to build a genuinely crazy theme (without breaking it)

Think in layers. LastWave's skin engine lets you combine **all** of these in one theme:

### A. Visual identity (`theme`)
- **Full palette (`dark` + `light`):** define `background`, `surface`, `container`, `ink`, `muted`, `accent`, `onAccent`, `line`, `error`. Keep contrast ≥ **4.5** for `ink` and ≥ **3** for `muted` / `onAccent` (CI `lint.py` checks this).
- **Shape language:** `corners` (`default` | `square` | `round`), `cornerScale` (`0`–`2`), `outline` (`0`–`4` dp for brutalist/wireframe cards).
- **Typography:** bundle `.ttf`/`.otf` fonts (include license `.txt` files) and set `theme.font`.
- **Atmosphere & feel:** `glass: false` (disable liquid glass if it clashes), `coverTint: false` (disable dynamic washes), `motion` (`fade` | `cut` | `flicker` | `glitch`) + `motionFps` (`4`–`30`), `press: "flicker"`.
- **Custom lyrics & queue skins:** `theme.lyrics: "terminal"` or `theme.queue: "tree"` (or object forms).
- **UI sounds:** `theme.sounds` (`tap`, `screen`, `open`, `close` — ≤ 1 MB each) + `soundVolume`.
- **Cold-start intro:** `startup` with `lines`, `image`, or an animated `shader` (`seconds` 0.5–3; tap skips).

### B. Multi-layer & reactive backgrounds (`player.background`)
- Static/simple: `color`, `gradient` (`colors` up to 8, `angle`), `image`, or `artwork` (`blur` 0–100, `dim` 0–1).
- Layered parallax/atmosphere: up to 4 `layers`, each with its own `type`, `opacity`, and `animation` (`drift`, `breathe`, `zoom`, or `{ "type", "seconds", "amount" }`).
- Moving media: `"media": "canvas"` (animated cover), `"video"` (synced music video), or `"loop"` with `"loop": "img/rain.mp4"` (`mp4`/`gif`/`webp`).
- Full shader background: `{ "type": "shader", "shader": { "file": "shaders/bg.agsl", "animated": true, "beat": true, "fallback": "#101018" } }`.

### C. AGSL shaders (`shaders/*.agsl`, ≤ 64 KB each)
- **Two kinds:**
  1. **Post-processing shader** (declares `uniform shader content;`): transforms whatever is behind it (`theme.screenShader`, `theme.coverShader`, `player.artwork.shader`). Android 13+ only. **CRITICAL:** Android evaluates it outside the cover bounds, so **always** start `main` with:
     ```glsl
     if (p.x < 0.0 || p.y < 0.0 || p.x > resolution.x || p.y > resolution.y) return half4(0.0);
     ```
  2. **Generative shader** (no `content` uniform): draws its own picture (premultiplied alpha). **Also runs on Android 7–12** (auto-translated to GLSL ES)! Always write floats like `2.0`, not `2`, and avoid `#` directives, `gl_` names, `toLinearSrgb`/`fromLinearSrgb`.
- **Available uniforms:** `float2 resolution`, `float time` (needs `"animated": true`), `float beat`, `bass`, `mid`, `treble` (needs `"beat": true`), `float progress`, `float playing`, `float2 touch` (`-1, -1` when idle), `layout(color) uniform half4 accent`, plus up to 16 custom `"uniforms"` bound to constants or `"$setting"` sliders.
- **Performance rule:** put shaders **below** buttons (a shader drawn over a button steals touches), and limit generative shaders to ≤ 4 on screen at once.

### D. Keyframe motion & audio-reactive choreography (`player.animations`)
Up to 32 named animations in `player.animations`:
- **Clocks:** `time` (loops/freezes on pause), `progress` (0–1 across song), `line` (0–1 across current lyric line), `word` (0–1 across word-timed syllable), `beat`, `bass`, `mid`, `treble`!
- **Properties:** `x`, `y` (`-2000`–`2000` dp), `scale` / `scaleX` / `scaleY` (`0`–`5`), `rotate` / `rotateX` / `rotateY` (`-3600`–`3600`°), `opacity` (`0`–`1`), `blur` (`0`–`64` dp, Android 12+).
- **Easings:** `linear`, `ease`, `ease-in`, `ease-out`, `ease-in-out`, `back-in`, `back-out`, `cubic-bezier(x1, y1, x2, y2)`.
- **Triggers on elements:**
  - `animate`: one name or up to 4 (they compose: moves/rotations/blurs add, scales/opacities multiply).
  - `enter`: name (or built-ins `fade`, `rise`, `drop`, `zoom`, `slidestart`, `slideend`), or `{ "animation": "rise", "eachSong": true }`.
  - `on`: one-shot reactions to `song`, `play`, `pause`, `like`, `unlike`, `open`, `beat`, `line`, `queue`. Start and end on the normal pose.
  - `states`: up to 8 conditional poses (`when: "!playing"`, `transition: "spring"` or `{ "stiffness": 20-5000, "damping": 0.1-1 }`).

### E. Multiple players, custom sheets, app pages & settings
- **Multiple Now Playing designs:** `players[]` (up to 8) and `variants[]` (up to 12 per player, JSON Merge Patch + `values`).
- **Custom bottom sheets:** `sheets[]` (up to 12) opened with `"action": "sheet:<id>"` — great for song info, quick controls, or theme controls. Remember: keep `"action": "speed"` inside any custom sound sheet instead of separate `equalizer`/`auto_eq` tiles!
- **Custom app pages (keep minimal for future-proofing):** `pages[]` (up to 12) can add standalone screens (`"action": "page:<id>"`, `"inSettings": true`) or replace `home` (never Settings/Skins/sign-in). **Avoid replacing `library`, `album`, `artist`, `playlist`, or `search`** — when a skin replaces those pages with hardcoded block lists, every new app feature (saved albums, followed artists, filters) misses that theme until edited. If you must replace `album`/`artist`, use the host-owned `header`/`artist` blocks so follow/unfollow and save/unsave buttons stay automatic. On `library` pages, keep `source: "top"` alongside newer optional sources like `source: "library"` on `albums`/`artists` so older app builds don't drop the shelf.
- **Do NOT put `nowplaying` on app pages** — the mini player already sits at the bottom (`lint.py` warns).
- **Rich user settings:** up to 40 `settings[]` (`slider`, `color`, `choice`, `switch`, `text`, `picture`), bound anywhere with `"$id"` or `"{$id}"`. Choice entries can carry a `"patch"` (JSON Merge Patch) to swap entire palettes, shaders, or player layouts live!
- **Slider trap:** sliders clamp at ±`1000000` — never pack `0xRRGGBB` into a slider. Use `type: "color"`.
- **Custom mini player:** `miniPlayer.blocks` gives you full block layout on the mini bar (52–80 dp).

### F. Live sandboxed Java code (`code/src/**/*.java`, Android 8.1+)
- Implement `com.lastwave.skin.api.SkinCode` (against `api/`), draw into a `surface` element (max 720 px/side, supports `fit: "pixel"`, `resolution: [w, h]`, virtual `controls` dpad/buttons, `"action": "fullscreen"`), and expose live `{code.name}` strings via `host.setText(...)`.
- Runs in an **isolated throwaway process** (no files, no network, no permissions).
- **Never commit `.dex` files** — CI compiles `code/src` with `javac` + `d8`.
- `host.runAction(...)` only supports `play`, `next`, `previous`, `shuffle`, `repeat`, `like`, `lyrics`, `queue`, `collapse`, and only right after a tap on the surface.

### G. Layout survival rules (prevent overlaps & clipping)
- Test mentally on **all 4 viewports** checked by `tools/lint.py`:
  - Small phone: `360 × 592` dp (`fontScale = 1.0`)
  - Small phone, large text: `360 × 592` dp (`fontScale = 1.3`)
  - Usual phone: `411 × 843` dp (`fontScale = 1.0`)
  - Landscape: `740 × 336` dp (`fontScale = 1.0`)
- Always give touch targets `minHeight: 48` (and `minWidth: 48` for narrow icon/text stacks).
- Use `"shrink": true` on artwork/surfaces/shader boxes inside columns so they shrink cleanly on short phones (minimum `72` dp) instead of pushing buttons off-screen.
- Avoid fixed fractional `"height"` on a `column` without `"weight"` — if children exceed it, the last controls silently disappear.
- Design a dedicated `landscape` layout instead of hoping portrait fits sideways.

---

## 3. Step-by-step: creating a new theme

1. Read [docs/skins.md](docs/skins.md), [docs/skins/blocks.md](docs/skins/blocks.md), [docs/skins/players.md](docs/skins/players.md), [docs/skins/shaders.md](docs/skins/shaders.md), [docs/skins/motion.md](docs/skins/motion.md), [docs/skins/pages.md](docs/skins/pages.md), [docs/skins/settings.md](docs/skins/settings.md), and [docs/skins/code.md](docs/skins/code.md) as needed.
2. Create `skins/<id>/` (`<id>` matches `^[a-z0-9][a-z0-9._-]{0,47}$`).
3. Write `skins/<id>/skin.json` with `"format": 1`, matching `"id"`, `"name"`, `"author"`, dotted `"version"` (e.g. `"1.0"`), `"description"`, and `"preview": "preview.png"`.
4. Add original/licensed assets only (include font license `.txt` files). Allowed extensions: `png`, `jpg`, `jpeg`, `webp`, `gif`, `json`, `ttf`, `otf`, `agsl`, `ogg`, `wav`, `mp3`, `mp4`, `dex`, `txt`.
   - Limits: ≤ 300 files, ≤ 24 MB/file, ≤ 8 MB `.dex`, ≤ 32 MB `.lwp`.
   - Optional store `screenshots` (up to 8, ≤ 2 MB each) stay out of the `.lwp`.
5. Verify every player, variant, landscape layout, and setting patch satisfies the **Now Playing checklist** above (especially `quality` and `speed`, zero `equalizer` / `auto_eq` / `autoEq`), and confirm you did **not** unnecessarily replace `library`, `album`, `artist`, `playlist`, or `search`.
6. **Never edit `index.json` or `sounds.json` by hand** — CI generates and commits them.
7. Open a PR or push to let **CI (`.github/workflows/build.yml`)** run:
   - `test_build` + `tools/build.py` (validates schema, compiles Java to dex, packs `.lwp`)
   - `test_lint` + `tools/lint.py` (checks overlaps, contrast, sliders, shaders, missing Now Playing controls)
8. Confirm CI prints `ok   skins/<id>` and `0 warning(s)` before merging.
9. **Always bump `"version"`** on every subsequent update so installed apps download the new hash.

## 4. Editing an existing theme

- Make the smallest clean diff; preserve formatting and unrelated settings/players.
- Audit **every** `player`, `players[]`, `variants[]`, `landscape`, `sheets[]`, `menu` array, and minified single-line `"patch"` inside `settings[]`.
- Case-insensitively scan for `equalizer` / `auto_eq` / `autoEq` before finishing.
- Confirm `"action": "quality", "when": "quality"` still exists on every player's first page and landscape page.

For the full engine and packaging architecture across both repos, read [forpirocoders.md](forpirocoders.md).

---

## 5. Sound modules (`sounds/<id>/`)

A sound module is a declarative DSP graph packaged as a `.lwp` (`sound.json` + square logo). It holds **no program code**, cannot touch files/accounts/network, and is simply toggled on/off by the listener.

### Hard rules & limits
- Folder: `sounds/<id>/` where `<id>` matches `^[a-z][a-z0-9_-]{0,31}$`.
- Required `sound.json` fields: `id`, `name`, `author`, dotted `version`, `logo`, `about` (≤ 160 chars), `blocks`.
- Logo: `"logo": "logo.png"` (`.png`, `.webp`, or `.jpg`, ≤ 512 KB, filename `^[A-Za-z0-9_-]{1,40}\.(png|webp|jpe?g)$`; square 512×512 filled to the edges).
- Package caps (`tools/build.py`): `sound.json` ≤ 256 KB, logo ≤ 512 KB, `.lwp` ≤ 2 MB, optional store `screenshots` ≤ 8 (≤ 2 MB each, excluded from `.lwp`).
- Graph caps: **96 blocks**, **160 movers + named values + picks combined**, **10 s total** across `delay` + `stutter`, **total weight ≤ 160** (e.g., `filter` = 1, `space` = 4, `chorus` = 5, `reverb` = 12, `ambience` = 14, `formula` ≈ 1 per 4 steps).
- **Never edit `sounds.json` by hand** — CI generates and commits it.
- Always bump `"version"` on updates.
- **Test in the app before opening a PR:** CI only checks structure/sizes; the app validates the full DSP graph (`Settings → Sound modules → +`).

### Signal routing & creative building blocks
- Audio flows through `blocks[]` top-to-bottom; the last block is the output.
- Route in parallel with `"in": "<earlier-block-id>"` or `"in": "song"` (dry signal), then combine with `mix` (`level`, `withLevel`; `-1` subtracts). Every block also supports `"mix": 0..1` (dry/wet).
- **Generators & wet-only blocks replace or omit the dry song — always blend them with `mix`:** `noise`, `crackle`, `tone`, `ambience`, `chorus`.
- **Available blocks:**
  - Utility/routing: `gain`, `mix`, `pan`, `width`
  - Tone & grit: `filter` (`lowpass`/`highpass`/`bandpass`/`notch`/`peak`/`lowshelf`/`highshelf`), `drive` (`soft`/`tube`/`tape`/`clip`/`fold` + `bias`), `crush`, `phaser`, `pitch` (`-12..12` st)
  - Dynamics: `compressor` (with optional `with` sidechain block!), `gate` (with optional `with` sidechain), `punch` (transient `attack`/`sustain`)
  - Space & time: `delay` (`cross`, stereo `offset`, `damping`), `reverb` (`room`/`hall`/`plate`, includes dry), `ambience` (custom wet-only reverb), `chorus` (wet-only), `stutter` (hold-triggered glitch/reverse loop), `space` (3D binaural head positioning: `around`, `up`, `distance`, `spread`)
  - Sources & custom DSP: `noise` (`white`/`pink`/`brown`), `tone` (with `apart` Hz for binaural beats), `crackle`, `formula` (per-sample expression, up to 16 stateful vars)

### Automation (`movers[]`), transitions & presets
- Any numeric setting can automate via `{ "from": ..., "to": ..., "by": "<mover-id>" }` (or `"$control"`):
  - `wave` (`sine`/`triangle`/`circle`/`square`), `drift` (slow random walk), `level` (envelope follower on `listen`), `beat` (hit detector on `listen`), `blend` (`when: "leaving" | "arriving"` for transitions), `math` (`x * y + add`), `map` (1–64 point curve/step sequencer from `x`), `formula` (~1500 Hz control-rate expression).
  - Tip: pair a `circle` wave with a `map` to craft custom rhythms, rhythmic gates, or LFO shapes!
- **Transitions** (optional, adjusts only — listener still toggles them on):
  - `"crossfade": { "seconds": 1..12, "curve": "smooth" | "dip" | "overlap" }`
  - `"automix": { "seconds": 4..30, "bassSwap": true|false, "beatMatch": true|false }`
- **Named values (`controls[]`, ≤ 48):** author-side constants (`default`, `switch`, `choice`, `{ "pick": "$venue", "values": [...] }`) so you can keep one clean manifest and produce variations by changing a default. (The app does not display these sliders to listeners.)
- **Formulas (`formula`):**
  - Read: `in`, `other`, `side` (`-1`/`1`), `rate`, `a`–`f`, `pi`.
  - Ops: `+ - * / % ^ < >`, `sin cos tanh exp log sqrt abs floor round min max random()`, `if(cond, a, b)`.
- **Good starter examples:** [sounds/orbit/sound.json](sounds/orbit/sound.json) (8D circling), [sounds/reverb/README.md](sounds/reverb/README.md) (wet-only ducked reverb send), and full reference in [docs/sounds.md](docs/sounds.md).

### Step-by-step: creating a new sound module
1. Read [docs/sounds.md](docs/sounds.md) and copy patterns from `sounds/`.
2. Create `sounds/<id>/sound.json` and `sounds/<id>/logo.png` (square, ≤ 512 KB).
3. Test directly inside **Settings → Sound modules → +** in the app (catches DSP/graph errors CI doesn't run).
4. Open a PR and verify CI prints `ok   sounds/<id>`.
5. Bump `"version"` on every update.
