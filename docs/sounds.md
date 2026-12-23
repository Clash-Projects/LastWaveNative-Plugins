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

The modules in [`sounds/`](../sounds) are full examples; [`sounds/orbit`](../sounds/orbit/sound.json) is a good one to start from.

`id` is lower-case letters, digits, `-` and `_`, starting with a letter, 32 at most. `about` is 160 characters at most.

## Logo

Drawn from shapes, so it is sharp at any size and needs no picture file. 4 KB at most. Without one the app shows the first letter of the name.

```json
"logo": {
  "size": 48,
  "background": ["#1A1446", "#6C3BE4"],
  "shapes": [
    { "path": "M6 27 a18 7.5 0 1 0 36 0 a18 7.5 0 1 0 -36 0 Z", "stroke": "#B9A5FF", "width": 2 },
    { "path": "M15 22 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0 Z", "fill": "#FFFFFF" }
  ]
}
```

`path` is SVG path data in a square of `size` by `size`; any drawing app can export it. `background` is one colour, or up to four from the
top left to the bottom right. Colours are `#RRGGBB` or `#AARRGGBB`. 24 shapes at most. The app rounds the corners.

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
| `drive` | `amount` dB, 0 to 36 (6); `shape`: `soft` `tube` `tape` `clip` `fold`; `bias` -1 to 1, lopsided and richer (0) |
| `crush` | `bits` 2 to 16 (8), `rate` Hz (12000) |
| `delay` | `time` ms up to 2000 (300), `feedback` up to 0.95 (0.3), `damping` Hz (8000), `cross` 0 to 1 (0), `offset` ms later on the right, up to 100 (0). Give echoes a `mix`, or only they are heard. A short, moving `time` makes chorus and tape wobble |
| `phaser` | `freq` Hz (800), `feedback` up to 0.9 (0.3) |
| `pan` | `position` -1 left to 1 right (0) |
| `width` | `centre` (1), `sides` (1), each 0 to 4 |
| `compressor` | `threshold` dB (-18), `ratio` (3), `attack` ms (10), `release` ms (150), `makeup` dB (0), `knee` dB, how gently it sets in, up to 24 (0); `with` another block turns this one down when that one is loud |
| `gate` | `threshold` dB (-40), `range` dB it turns down (60), `attack` ms (1), `release` ms (100); `with` another block opens it when that one is loud |
| `punch` | `attack` dB on the start of each hit, `sustain` dB on what follows, both -24 to 24 (0) |
| `reverb` | `space`: `room` `hall` `plate`; `amount` 0 to 1 (0.35). Ready-made, song included |
| `ambience` | a room of your own, only the echoes: `size` 0.2 to 2 (1), `decay` seconds 0.1 to 30 (2), `predelay` ms up to 250 (10), `damping` Hz (6000), `lowcut` Hz (120), `motion` 0 to 1 (0.3), `width` 0 to 1 (1) |
| `chorus` | only the extra voices: `voices` 1 to 6 (3), `rate` per second (0.6), `depth` ms up to 15 (3), `delay` ms up to 50 (12), `spread` 0 to 1 (1) |
| `stutter` | repeats the last moment while `hold` is 0.5 or more (1): `time` ms, 10 to 2000 (125), `reverse` (false) |
| `pitch` | `semitones` -12 to 12 (0) |
| `noise` | `level` 0 to 1 (0.02), `colour`: `white` `pink` `brown` |
| `tone` | `shape`: `sine` `triangle` `saw` `square`; `freq` Hz (220), `level` 0 to 1 (0.1), `apart` how many Hz more in the right ear, for binaural beats (0) |
| `crackle` | `level` 0 to 1 (0.1), `rate` clicks per second (6) |
| `space` | 3D for headphones: `around` degrees, 90 is right (0), `up` degrees (0), `distance` 0.3 to 20 (1), `spread` degrees between left and right (60) |
| `formula` | your own maths, see below |

`noise`, `crackle` and `tone` replace what comes in, and `ambience` and `chorus` leave the song itself out, so join them with a `mix`.

## Moving a setting

A setting is a number, `true` or `false`, a control (`"$room"`), one value for each answer of a choice (see [Controls](#controls)), or something that moves:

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
| `map` | your own curve or pattern: looks up `x` (0 to 1) in `points`, 1 to 64 numbers from 0 to 1. `smooth` (true) draws a line between them; false makes steps |
| `formula` | your own logic, from settings `a` to `f`; `in` is how loud `listen` is |

A `circle` wave through a `map` gives any wave shape or rhythm. This one opens and shuts eight times a turn:

```json
{ "id": "turn", "type": "wave", "shape": "circle", "rate": 0.5 },
{ "id": "chop", "type": "map", "x": { "from": 0, "to": 1, "by": "turn" }, "points": [1, 0, 1, 1, 0, 1, 0, 1], "smooth": false }
```

`math` and `formula` may give any number. To use it as it is, write `{ "from": 0, "to": 1, "by": "name" }`. For the `time` of a `delay` or
`stutter`, let it give 0 to 1 and put the longest time in `to`: that is how much of the song is kept.

A mover's settings can move too, by movers above it.

## How songs meet

```json
"crossfade": { "seconds": 8, "curve": "overlap" },
"automix": { "seconds": 20, "bassSwap": true, "beatMatch": false }
```

All parts are optional, and each can be a control: `seconds` a slider, `bassSwap` and `beatMatch` a switch, `curve` a choice whose options have the curve as `value`. Crossfade takes 1 to 12 seconds and the curves `smooth`, `dip`
(one ends, then the next starts) and `overlap`. AutoMix takes 4 to 30 seconds. A module can only adjust these;
turning them on is up to the listener.

## Controls

What the listener can set. Every one has `id`, `label`, and optionally `default`, `about` (a line of help) and `group`.
Controls of a `group` sit together under its name, folded until opened, so put the few that matter most in none.

```json
{ "id": "speed", "label": "Speed", "min": 0.02, "max": 0.5, "default": 0.09, "unit": "turns/s", "scale": "log" },
{ "id": "anchor", "label": "Keep the bass still", "type": "switch", "default": true, "group": "Bass" },
{ "id": "venue", "label": "Place", "type": "choice", "options": ["Studio", "Club", "Cathedral"], "default": "Club" }
```

- **Slider** (when there is no `type`): `min` (0), `max` (1), `unit`, `step`, and `scale`: `log` for speeds, times and Hz, so each doubling gets the same room.
  Without a unit the app shows a percentage.
- **`switch`**: `true` or `false`; 1 or 0 to a setting.
- **`choice`**: 2 to 12 `options`. `"$venue"` gives a setting the number of the option, from 0. An option can carry its own value instead:
  `{ "label": "Hard", "value": "clip" }` or `{ "label": "Fast", "value": 0.4 }`.

One choice or switch can set as many things as you like, each to its own values:

```json
"decay": { "pick": "$venue", "values": [0.3, 0.9, 6] },
"damping": { "pick": "$venue", "values": [9000, 4000, 5500] }
```

48 controls at most.

## Presets

Ready-made settings, one tap each. Controls a preset leaves out go to their default. 16 at most.

```json
"presets": [
  { "name": "Classic", "values": {} },
  { "name": "Cathedral", "values": { "venue": "Cathedral", "speed": 0.05, "anchor": false } }
]
```

## Formulas

```json
{ "type": "formula", "a": 0.1, "formula": "low = low + (in - low) * a; tanh(low * 2)" }
```

It runs for every sample, and the last part is the new sample. Names you give a value are remembered until the
next sample, 16 at most. In a mover it runs about 1500 times per second instead, once for both sides.

- Read: `in`, `other` (the other side), `side` (-1 left, 1 right), `rate` (samples per second), `a` to `f` (this block's settings), `pi`
- Use: `+ - * / % ^ < >`, `sin cos tanh exp log sqrt abs floor round min max random()`, `if(test, yes, no)`

## Limits

96 blocks, 160 movers, controls and picks together, 10 seconds of `delay` and `stutter` in all, and a total weight of 160 (a filter weighs 1, `space` 4,
`chorus` 5, `reverb` 12, `ambience` 14, a formula about 1 for every four steps).
LastWave keeps a module near the song's own loudness, and switches off one the phone cannot keep up with.

## Sharing it

Put it in `sounds/<id>/sound.json`, where the folder is its `id`, and open a pull request. Raise `version` with every update.
