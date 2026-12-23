# Sound modules

A sound module is one text file, `sound.json`. It can change the sound itself (8D, 3D, lo-fi, your own
effects) and how songs meet (crossfade and AutoMix). It holds no program code and cannot reach files,
accounts or the internet.

Add one in the app under **Settings → Sound modules**, with **+**. If something is wrong the app says what.

```json
{
  "id": "orbit",
  "name": "8D Orbit",
  "author": "You",
  "version": "1.0",
  "about": "The song circles your head.",
  "controls": [{ "id": "room", "label": "Room", "min": 0, "max": 0.6, "default": 0.2 }],
  "movers": [{ "id": "turn", "type": "wave", "shape": "circle", "rate": 0.1 }],
  "blocks": [
    { "type": "space", "around": { "from": 0, "to": 360, "by": "turn" } },
    { "type": "reverb", "space": "hall", "amount": "$room" }
  ]
}
```

`id` is lower-case letters, digits, `-` and `_`, starting with a letter, 32 at most. `about` is 160 characters at most.

## Blocks

The song goes through `blocks` from top to bottom and the last one is what you hear. A block listens to the
one above it, unless `in` names another: an earlier block's `id`, or `song` for the untouched song. That is how
you split the sound and run parts side by side; `mix` joins two again. Every block also takes `mix`, from 0
(not used) to 1 (only this block).

| Type | Settings (default) |
|---|---|
| `gain` | `level` 0 to 4 (1) |
| `mix` | `with` a second block, `level` (1), `withLevel` (1); -1 subtracts |
| `filter` | `shape`: `lowpass` `highpass` `bandpass` `notch` `peak` `lowshelf` `highshelf`; `freq` Hz (1000), `q` (0.707), `gain` dB (0) |
| `drive` | `amount` dB, 0 to 36 (6) |
| `crush` | `bits` 2 to 16 (8), `rate` Hz (12000) |
| `delay` | `time` ms up to 2000 (300), `feedback` up to 0.95 (0.3), `damping` Hz (8000), `cross` 0 to 1 (0). Give echoes a `mix`, or only they are heard. A short, moving `time` makes chorus and tape wobble |
| `phaser` | `freq` Hz (800), `feedback` up to 0.9 (0.3) |
| `pan` | `position` -1 left to 1 right (0) |
| `width` | `centre` (1), `sides` (1), each 0 to 4 |
| `compressor` | `threshold` dB (-18), `ratio` (3), `attack` ms (10), `release` ms (150), `makeup` dB (0); `with` another block turns this one down when that one is loud |
| `reverb` | `space`: `room` `hall` `plate`; `amount` 0 to 1 (0.35) |
| `pitch` | `semitones` -12 to 12 (0) |
| `noise` | `level` 0 to 1 (0.02) |
| `crackle` | `level` 0 to 1 (0.1), `rate` clicks per second (6) |
| `space` | 3D for headphones: `around` degrees, 90 is right (0), `up` degrees (0), `distance` 0.3 to 20 (1), `spread` degrees between left and right (60) |
| `formula` | your own maths, see below |

`noise` and `crackle` replace what comes in, so join them with a `mix`.

## Moving a setting

A setting is a number, a control (`"$room"`), or something that moves:

```json
"freq": { "from": 200, "to": 4000, "by": "turn" }
```

`by` is a mover's `id` or a `$control`.

| Mover | Gives 0 to 1 from |
|---|---|
| `wave` | `shape`: `sine` `triangle` `circle` `square`; `rate` per second (0.2), `phase` (0). `circle` runs 0 to 1 and starts over, for going around |
| `drift` | a slow random walk, `rate` (0.2) |
| `level` | how loud `listen` (a block, or the song) is; `attack` ms (10), `release` ms (200), `gain` (1) |
| `beat` | jumps to 1 on each hit in `listen`, `release` ms (200) |
| `blend` | `when`: `leaving` is 0, then rises to 1 as this song fades out; `arriving` starts at 1 as it comes in and falls to 0 |
| `math` | `x` × `y` + `add`, to combine others |

A mover's settings can move too, by movers above it.

## How songs meet

```json
"crossfade": { "seconds": 8, "curve": "overlap" },
"automix": { "seconds": 20, "bassSwap": true, "beatMatch": false }
```

All parts are optional, and `seconds` can be a control. Crossfade takes 1 to 12 seconds and the curves `smooth`, `dip`
(one ends, then the next starts) and `overlap`. AutoMix takes 4 to 30 seconds. A module can only adjust these;
turning them on is up to the listener.

## Controls

The sliders people get: `id`, `label`, `min` (0), `max` (1), `default`, and an optional `unit`. Without a unit
the app shows a percentage. 16 at most.

## Formulas

```json
{ "type": "formula", "a": 0.1, "formula": "low = low + (in - low) * a; tanh(low * 2)" }
```

It runs for every sample, and the last part is the new sample. Names you give a value are remembered until the
next sample, 8 at most.

- Read: `in`, `other` (the other side), `side` (-1 left, 1 right), `rate` (samples per second), `a` to `f` (this block's settings), `pi`
- Use: `+ - * / % ^ < >`, `sin cos tanh exp log sqrt abs floor round min max random()`, `if(test, yes, no)`

## Limits

48 blocks, 32 movers and controls together, 6 seconds of `delay` in all, and a total weight of 100 (a filter weighs 1, `space` 4, a reverb 12).
LastWave keeps a module near the song's own loudness, and switches off one the phone cannot keep up with.

## Sharing it

Put it in `sounds/<id>/sound.json`, where the folder is its `id`, and open a pull request. Raise `version` with every update.

For a complete wet-only reverb send with filtering, ducking, controls and presets,
see [Afterglow Reverb](../sounds/reverb/README.md). Its compatibility note lists the newer app features it needs.
