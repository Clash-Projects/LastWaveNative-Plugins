# Architecture Guide (`forpirocoders.md`)

Deep technical guide to the LastWave Native **skin/theme** and **sound module** architecture across both repositories:
- **Plugins / themes repo:** `Clash-Projects/LastWaveNative-Plugins`
- **Android host app:** `Clash-Projects/LastWave-Native`

> **Core architectural invariants — theme safety & feature parity**
>
> 1. **Now Playing feature parity:** Skins own **presentation, layout, motion, shaders, and app chrome** — never **feature availability**. Every theme must keep every Now Playing control and dialog reachable (including `quality` → `SignalPathHost` and `speed` → unified `AudioControlsSheet`).
> 2. **Change Now Playing, not app data pages:** Prefer styling via `theme`, chrome, sounds, shaders, mini player, and Now Playing (plus optional `home`). Avoid replacing `library`, `album`, `artist`, `playlist`, or `search` so new app features automatically appear in every theme.
> 3. **Host-owned actions & backward-compatible sources:** When a skin does replace `album`/`artist`, page actions (follow/unfollow, save/unsave) live in `SkinSubjectHeader` / `SkinArtistBanner` — never hardcoded in `skin.json`. Newer optional sources (like `source: "library"` on `albums`/`artists`) must keep `source: "top"` alongside them because `SkinPagesParser` silently drops unknown `source` values on older builds.
>
> For the concise agent checklist, see [forwifecoders.md](forwifecoders.md).

---

## 1. End-to-End Flow

```mermaid
flowchart LR
    A["skins/&lt;id&gt;/skin.json + assets + code/src"] --> B["CI: tools/build.py"]
    B --> C["Deterministic &lt;id&gt;-&lt;ver&gt;-&lt;sha12&gt;.lwp"]
    B --> D["index.json (SHA-256, size, versions[≤5])"]
    C --> E["GitHub Release: lwp"]
    D --> F["Android: OnlineSkins / SkinStore"]
    E --> F
    F --> G["SkinParser + SkinLookSync"]
    G --> H["SkinPlayerScreen / SkinAppPages / SkinTheming"]
    H --> I["SkinActionHost → Native Sheets (SignalPathHost, AudioControlsSheet)"]
    H --> J["AGSL / GLSL ES Shaders &amp; Isolated SkinCode Process"]
```

---

## 2. Plugins Repository & CI (`LastWaveNative-Plugins`)

### Directory layout
```
skins/<id>/
  skin.json              # Declarative manifest (format 1)
  preview.png            # Preview shown in Settings → Skins
  fonts/ img/ icons/     # Bundled assets (relative paths only; include font licence .txt)
  shaders/*.agsl         # AGSL shaders (≤ 64 KB each)
  sounds/                # Optional UI sound files (tap/screen/open/close, ≤ 1 MB each)
  code/src/**/*.java     # Optional Java source compiled against api/ (never commit .dex)
api/com/lastwave/skin/api/
  SkinCode.java          # Entry interface (public no-arg constructor)
  SkinEvent.java         # SONG, PLAY, PAUSE, BEAT, TOUCH, SETTING, KEY
  SkinFrame.java         # Per-frame playback/audio state
  SkinHost.java          # setText, runAction, setFrameRate, version
tools/build.py           # Strict validator, javac + d8 compiler, deterministic zipper, index generator
tools/lint.py            # Static viewport/overlap, contrast, shader, slider & Now Playing checker
```

### Hard packaging limits (`tools/build.py`)
- `FORMAT = 1`, `id` regex `^[a-z0-9][a-z0-9._-]{0,47}$`, dotted `version` `^\d+(\.\d+){0,3}$`.
- Allowed extensions: `png`, `jpg`, `jpeg`, `webp`, `gif`, `json`, `ttf`, `otf`, `agsl`, `ogg`, `wav`, `mp3`, `mp4`, `dex`, `txt` (`txt` rides along for font licenses; skipped on import).
- Caps: `MAX_FILES = 300`, `MAX_FILE = 24 MB`, `MAX_DEX = 8 MB`, `MAX_LWP = 32 MB`, `MAX_OLDER = 5` prior versions kept in `index.json` / release.
- Store `screenshots` (≤ 8, ≤ 2 MB each) are indexed separately and excluded from the `.lwp`.
- Committed `.dex` files are **rejected**; CI always compiles `code/src` from reviewed source using `javac` + `d8`.
- Fixed zip timestamps make packaging deterministic: unchanged skins produce identical SHA-256 hashes.

### CI workflow (`.github/workflows/build.yml`)
1. `test_build` + `python3 tools/build.py --out dist` (hard gate).
2. `test_lint` + `python3 tools/lint.py` (warning-only gate; checks 4 virtual screens: `360×592`, `360×592@1.3x`, `411×843`, `740×336`, contrast ratios, slider bounds `±1e6`, AGSL `resolution` guards, `nowplaying` on app pages, and the `CONTROLS` parity map).
3. On pushes to `main` only (skipped on PRs and `workflow_dispatch`): uploads new `.lwp` assets to release `lwp`, commits `index.json`/`sounds.json`, and deletes unreferenced release assets.

---

## 3. Android Host Skin Engine (`LastWave-native`)

### Data & parsing layer (`app/src/main/java/com/lastwave/app/data/skin/`)
| Area | Files |
|---|---|
| Core model & actions | `Skin.kt` (`SkinAction` enum), `SkinBlocks.kt`, `SkinMoreBlocks.kt`, `SkinPages.kt`, `SkinPlayers.kt`, `SkinChrome.kt`, `SkinSettings.kt`, `SkinAnimation.kt`, `SkinCondition.kt`, `SkinSurface.kt` |
| Parsing | `SkinParser.kt`, `SkinMotionParser.kt`, `SkinJson.kt` — normalizes action strings ignoring case, `_`, and `-` |
| Storage & catalog | `SkinStore.kt`, `OnlineSkins.kt`, `PluginCatalog.kt`, `GithubLink.kt`, `SkinGallery.kt`, `SkinSet.kt`, `SkinMedia.kt` |
| Theme / look sync | `SkinLooks.kt`, `SkinLookSync.kt`, `SkinLookRestore.kt`, `SkinListLooks.kt` |
| Code metadata | `SkinCode.kt` |

### UI & runtime layer (`app/src/main/java/com/lastwave/app/ui/skin/`)
| Area | Files |
|---|---|
| Global theming & chrome | `SkinTheming.kt`, `SkinChromeLooks.kt`, `SkinAppBackground.kt`, `SkinGlass.kt`, `SkinShapes.kt`, `SkinPress.kt`, `SkinMotion.kt`, `SkinSounds.kt`, `SkinIntro.kt` |
| Now Playing & mini bar | `SkinPlayerScreen.kt`, `SkinPlayerPicker.kt`, `SkinFreePage.kt`, `SkinBlockViews.kt`, `SkinMoreBlockViews.kt`, `SkinMiniPlayer.kt`, `SkinMiniBlocks.kt`, `SkinPanels.kt` |
| State & conditions | `SkinState.kt` (`shows()`, `state()`, `stateToken()`) |
| Actions & native sheets | `SkinActions.kt` (`perform()`, `SkinActionHost()`) |
| Lyrics & queue renderers | `SkinLyricsView.kt`, `SkinLyricRows.kt`, `SkinLyricsTools.kt`, `SkinTerminalLyrics.kt`, `SkinQueueView.kt`, `SkinQueueReorder.kt`, `SkinTreeQueue.kt` |
| Custom sheets & app pages | `SkinSheets.kt`, `SkinAppPages.kt`, `SkinPageBlocks.kt`, `SkinPageAppBlocks.kt`, `SkinPagesViewModel.kt`, `SkinSettingsLink.kt`, `SkinSettingsSheet.kt` |
| Shaders, media & motion | `SkinShader.kt`, `SkinShaderSource.kt`, `SkinGlView.kt`, `SkinMovingBackground.kt`, `SkinMovingCover.kt`, `SkinBeat.kt`, `SkinElementMotion.kt`, `SkinSubject.kt` |
| Sandboxed code runtime | `SkinCodeSurface.kt`, `SkinCodePad.kt`, `SkinCodeRow.kt` |
| Marketplace | `SkinsScreen.kt`, `SkinsViewModel.kt`, `SkinColorPicker.kt`, `MarketplaceScreen.kt`, `PluginMarket.kt`, `PluginMarketViews.kt`, `SkinGalleryList.kt`, `SkinGalleryViewModel.kt`, `SkinDetail.kt`, `SkinPartsSection.kt`, `SkinLocked.kt`, `SkinCard.kt`, `SkinBubbleMenu.kt` |

---

## 4. Key Runtime Contracts & Subtle Gotchas

### A. Feature-parity action mapping (`SkinActions.kt`)
Both `ui/player/FullPlayer.kt` and `ui/skin/SkinActions.kt` invoke the **exact same** Compose overlays:

| Action | Opens | Parity notes |
|---|---|---|
| `quality` | `SignalPathHost(player, done)` | Fidelity / Signal Path sheet (codec, route, direct output, exclusive endpoint, bit-perfect, glitches, underruns). |
| `speed` | `AudioControlsSheet(player, state, ...)` | **Unified** tray: in-app volume, slowed/speed, pitch, reverb (when available), Equalizer & Auto EQ buttons below (plus Music Haptics when enabled). Styled with the active skin's `MaterialTheme` & `SkinCornerShape`. |
| `equalizer` | `EqualizerDialog(...)` | Direct dialog — bypasses `AudioControlsSheet`. Avoid in themes. |
| `auto_eq` / `autoEq` | `AutoEqDialog(...)` | Direct dialog — bypasses `AudioControlsSheet`. Avoid in themes. |

**Sheet-switching safety:**
```kotlin
val done: () -> Unit = { if (actions.open == action) actions.open = null }
```
When `AudioControlsSheet` calls `onDismiss()` and then `onOpenEqualizer()` / `onOpenAutoEq()`, the new `actions.open` is already different from `action`, so `done()` never closes the newly opened dialog.

### B. Backward-compatible quality tokens (`SkinState.kt`)
- Unknown condition names return `null` (evaluated as `false`).
- `"quality" -> "true"` intentionally hides `"when": "quality"` badges on older app builds that lack `SkinAction.QUALITY` / `{quality}`.
- `{quality}`, `{qualityname}`, and `{qualityformat}` call `qualityBadgeText`, `qualityTitle`, and `songQualityLabel` from `playback/QualityBadge.kt`, matching the default player verbatim (including live quality-switch labels).

### C. Shader pipeline (`SkinShader.kt` / `SkinShaderSource.kt` / `SkinGlView.kt`)
- **Post-process shaders** (`uniform shader content;`) require Android 13+ (`RuntimeShader`). Android evaluates them outside element bounds, so missing the `resolution` clip guard lets them bleed over the whole page.
- **Generative shaders** (no `content` uniform) run on Android 13+ via AGSL **and** on Android 7–12 by translating AGSL to GLSL ES (`SkinGlView.kt`).
- `SkinShader` logs compile errors under tag `SkinShader` with original line numbers, and auto-disables persistently slow shaders until app restart.
- Touch-handling caveat: a generative shader overlay consumes taps, so layer it beneath interactive controls.

### D. Motion & audio clocks (`SkinElementMotion.kt` / `SkinBeat.kt`)
- Supports keyframe timelines driven by `time`, `progress`, `line`, `word`, `beat`, `bass`, `mid`, `treble`.
- Multiple `animate` entries compose (offsets/rotations/blurs add; scales/opacities multiply).
- Honors Android's reduced-motion setting: loops/events/music clocks stop, `enter`/`once` snap to final keyframe, while `progress`/`line` keep tracking the song.

### E. Sandboxed `SkinCode` isolation (`SkinCodeSurface.kt`)
- Runs inside an **isolated Android process** with no filesystem, DB, account, network, or permission access, and no binder back into LastWave.
- User approval is pinned to the `.dex` SHA-256; updating the `.dex` resets consent to off.
- Strict watchdogs: 10 s first frame, 3 s subsequent frames, max 720 px/side. 3 consecutive crashes/hangs disable the code until re-enabled.
- API v2 adds `KEY` events, `setFrameRate(1..60)` (capped at 30 on battery saver), and `version()`; wrap v2 calls in `try { ... } catch (LinkageError)` for v1 compatibility.

### F. JSON Merge Patch resolution (`players[]`, `variants[]`, `settings[]`)
- Option patches apply first, then `settings[].choices[].patch` and player `variants[].patch` using JSON Merge Patch semantics (objects merge, `null` removes keys, arrays/primitives replace wholesale).
- Many skins embed minified single-line JSON patches — always parse structurally (not naive regex) when writing migration or audit scripts.
- Static lint (`tools/lint.py`) checks only default setting values (`resolved(skin)`), so manually verify non-default player styles, variants, and choice patches preserve every Now Playing control.

### G. Host-owned app pages & backward-compatible sources (`SkinSubject.kt`, `SkinPages.kt`)
- **Theme Now Playing & tokens, not data pages:** Native `Library`, `Album`, `Artist`, `Playlist`, and `Search` pages automatically inherit app theme colors/fonts/shapes and every future feature. Only override them when a skin genuinely needs a different layout.
- **Keep actions inside host blocks:** `SkinSubjectHeader` (`SkinPageBlocks.kt`) and `SkinArtistBanner` (`SkinPageAppBlocks.kt`) render follow/unfollow and save/unsave buttons from `SkinSubject.saveAction`, so every existing and local theme using `header` / `artist` blocks stays safe without `skin.json` changes.
- **Additive sources only:** `SkinPagesParser` drops any unknown `source` value silently. Never replace `source: "top"` with a newer source (e.g., `source: "library"` on `albums`/`artists`) without keeping `source: "top"` so older app builds keep working.

---

## 5. Deeper Docs

- Format overview: [docs/skins.md](docs/skins.md)
- Blocks, actions & tokens: [docs/skins/blocks.md](docs/skins/blocks.md)
- Players, variants, sheets, menus & mini bar: [docs/skins/players.md](docs/skins/players.md)
- Chrome & looks: [docs/skins/chrome.md](docs/skins/chrome.md), [docs/skins/looks.md](docs/skins/looks.md)
- Lyrics: [docs/skins/lyrics.md](docs/skins/lyrics.md)
- Shaders & moving covers: [docs/skins/shaders.md](docs/skins/shaders.md)
- Motion & clocks: [docs/skins/motion.md](docs/skins/motion.md)
- App pages & startup intro: [docs/skins/pages.md](docs/skins/pages.md)
- Settings & patches: [docs/skins/settings.md](docs/skins/settings.md)
- Sandboxed code API: [docs/skins/code.md](docs/skins/code.md)
- Gallery metadata: [docs/skins/gallery.md](docs/skins/gallery.md)
- Sound modules: [docs/sounds.md](docs/sounds.md)

---

## 6. Sound Modules Architecture (`sounds/` ↔ `data/sound/` ↔ `cpp/SoundGraph`)

Sound modules are pure declarative DSP graphs with **no executable code** (unlike `SkinCode`):

```mermaid
flowchart LR
    A["sounds/&lt;id&gt;/sound.json + logo"] --> B["CI: tools/build.py"]
    B --> C["&lt;id&gt;-&lt;ver&gt;-&lt;sha12&gt;.lwp + sounds.json"]
    C --> D["Android: PluginCatalog / SoundModules"]
    D --> E["SoundSpec + SoundFormula + SoundTransitions"]
    E --> F["C++ Engine: SoundGraph.cpp/.h (DspProcessor / AudioEngine)"]
```

### Packaging caps (`tools/build.py`)
- `SOUND_ID`: `^[a-z][a-z0-9_-]{0,31}$`; `LOGO`: `^[A-Za-z0-9_-]{1,40}\.(png|webp|jpe?g)$`.
- Size limits: `MAX_SOUND = 256 KB`, `MAX_LOGO = 512 KB`, `MAX_SOUND_LWP = 2 MB`.
- CI validates manifest metadata, ID/filename rules, and size limits only — it does **not** compile or validate the DSP graph semantics. Authors must load the module in LastWave (**Settings → Sound modules → +**) to run full graph validation.

### Android & C++ host files (`LastWave-native`)
| Layer | Files |
|---|---|
| Kotlin spec & validation | `app/src/main/java/com/lastwave/app/data/sound/SoundSpec.kt`, `SoundModules.kt`, `SoundFormula.kt`, `SoundTransitions.kt` |
| Marketplace & UI | `data/skin/PluginCatalog.kt`, `ui/sound/SoundModulesScreen.kt`, `ui/sound/SoundModulesViewModel.kt`, `ui/skin/PluginMarket.kt`, `PluginMarketViews.kt` |
| Native C++ DSP runtime | `app/src/main/cpp/SoundGraph.h`, `SoundGraph.cpp`, integrated with `DspProcessor.h/.cpp` and `AudioEngine.h/.cpp` |

### Runtime invariants & budgets
- **Static graph limits:** ≤ 96 blocks, ≤ 160 movers + controls + picks combined, ≤ 10 s cumulative `delay` + `stutter` buffer, total DSP weight ≤ 160 (`filter` = 1, `space` = 4, `chorus` = 5, `reverb` = 12, `ambience` = 14, `formula` ≈ 1 per 4 ops).
- **Execution rates:** `formula` blocks run per audio sample (max 16 persistent state variables); `formula` movers run at ~1500 Hz control rate once for both channels.
- **Safety:** host normalizes loudness near the source track and automatically disables a module if the device cannot keep up in real time.
- **Transitions:** `crossfade` (1–12 s) and `automix` (4–30 s) only override tuning parameters; enabling/disabling crossfade or AutoMix remains controlled by the listener. `blend` movers (`leaving` / `arriving`) expose transition progress inside the DSP graph.
