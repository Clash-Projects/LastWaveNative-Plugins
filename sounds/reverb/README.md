# Afterglow Reverb

A reverb for listening to complete songs: from a close room to a long, warm hall,
with the original vocal, bass and drum attacks kept in front. It does not slow
the song, shift its pitch, add noise or change crossfade/AutoMix settings.

## Install

Import the generated `sound-reverb-2.0-<hash>.lwp` using
**Settings → Sound modules → +**. After this module is merged and CI publishes
it, it also appears in the online sound-module list. The package contains
`sound.json` and a 512 × 512 PNG logo, not a skin manifest. Importing the bare
`sound.json` also works while developing, without the packaged logo.

**Compatibility:** this module needs the app's `.lwp` sound-module importer,
`ambience` block, compressor `knee`, and presets. These are in the app's
`feat/app-skins` branch. Older app builds without them reject the module.
Do not substitute `reverb` for `ambience`:
`ambience` is wet-only, while `reverb` also includes dry audio.

## Start here

| Preset | Use |
|---|---|
| Clean Room | Short, restrained space for busy or already reverberant mixes |
| Warm Hall | The default: a 2.4-second, gently darkened hall |
| Vocal Air | Longer pre-delay and stronger ducking for vocal-heavy songs |
| Dreamscape | A longer, more obvious tail for spacious reverb edits |

- **Reverb:** the return level, up to 0.6. Zero is an unchanged dry signal.
- **Clarity:** how strongly the song ducks the reverb; zero disables ducking,
  not the separate tail-level compressor. This follows the whole mix, not
  an extracted vocal stem.
- **Decay:** 0.6–5 seconds. This sets the tank's nominal decay; filtering and
  modulation also affect the audible tail, so it is not an exact broadband RT60.
- **Room size:** the spacing of reflections, independent of decay.
- **Pre-delay:** 0–80 ms before the tank is fed. The reflections add their own
  travel time; this is not an exact first-echo time.
- **Warmth:** lowers the feedback damping cutoff from 9.5 kHz to 2.6 kHz.
- **Stereo width:** changes only the tail, from mono to full stereo. It never
  widens or phase-inverts the dry song.

For a song that already has a big reverb, start with Clean Room or reduce Reverb
and Decay. Dreamscape is an effect, not a mastering preset. Listen at a sensible
volume and compare at matched loudness; no one setting suits every song or
pair of headphones.

## Signal path

```text
song ─────────────────────────────────────────────────────────── dry ─┐
  └─ high-pass ─ low-pass ─┬─ early echoes ─ width ───┐                │
                           ├─ short ambience ─────────┼─ tail compressor ─ ducking ─ output
                           └─ long ambience ─ softer ─┘                    ↑ key: song
```

Only the send is filtered: a 180 Hz high-pass keeps deep bass out of the tank,
and a 9.5 kHz low-pass softens the input. Three wet-only returns share
that send: quiet crossed echoes a few milliseconds apart draw the walls, a short
ambience fills the gap behind them, and a long one from the app's eight-line
feedback-delay network is the tail, with modest fixed modulation. Warmth also
takes a little off the long tail around 2.8 kHz.
A soft-knee compressor controls the return, then a second compressor keyed by
the unmodified song ducks it. Neither compresses the dry path.

As Reverb rises from 0 to 0.6, the dry gain falls linearly from 1 to 0.78 to leave
some summing headroom. This is a parallel send, not a 100% wet crossfade or a
brick-wall limiter. At zero, dry gain is exactly 1 and return gain exactly 0.
The chain uses twelve blocks with an engine weight of 41, below even the original
48-block/100-weight module budget. It uses no formulas, code, samples, network
access or permissions.

The original logo is drawn in `logo.svg` and exported to `logo.png`; the SVG and
this README are not included in the installable package.

## Research and validation

The design uses standard reverb techniques rather than an EQ preset pretending
to be a reverb:

- [FabFilter Pro-R 2 main controls](https://prod.fabfilter.com/help/pro-r/using/maincontrols):
  pre-delay separates the source from its tail; ducking brings the source forward
  while allowing the reverb to return in the gaps.
- [Valhalla DSP reverb mixing tips](https://valhalladsp.wordpress.com/2009/08/02/more-general-reverb-tips/):
  filter a reverb send/return to avoid muddy bass, and consider compression of
  the return. The specific frequencies and compressor settings here are our
  starting points, not settings copied from another plugin.
- [Julius O. Smith, Feedback Delay Networks](https://www.dsprelated.com/freebooks/pasp/Feedback_Delay_Networks_FDN.html):
  the algorithm family used by LastWave's existing `ambience` engine. No
  third-party DSP implementation or impulse-response recording is bundled.

Repository regression tests run with `python3 -m unittest discover -s tools`;
`python3 tools/build.py --out dist` builds the installable `.lwp` and generated
catalogue without editing the checked-in `sounds.json`.

Version 1.0 was also checked against the app's parser and native sound engine
at commit `8946897b7a9d38bb7880938047a99a941853a6a4`: all four presets,
individual control endpoints and all 128 combinations of endpoints (147
configurations including the defaults). Extra impulse and control-sweep checks
at 44.1, 48 and 96 kHz cover dry bypass, pre-delay, decaying tails, mono return,
wet-only ducking and finite output. These are offline engine checks, not an
Android device or listening test. Version 2.0 was played through the engine at its
default settings only (level, peak and cost).

Device listening is still necessary: compare all presets on headphones and
speakers, check mono playback, and move the controls during a sustained tail.
Automated checks cannot establish that an effect sounds perfect on every mix.
