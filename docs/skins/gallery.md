# Skin gallery

**Settings → Skins** lists three sections:

- **Installed**: the skins on this phone.
- **Samples**: skins that ship inside the app. **Get** installs one and turns it on. Once installed it is an
  ordinary skin: edit it, export it or delete it like any other. Deleting it brings back its **Get** button.
- **Online**: skins shared through this repository. The list loads when you tap **Browse online skins**, or
  when you open the page with a skin from Samples or Online installed, to look for updates.

## Online skins

The list is [`index.json`](../../index.json) on the `main` branch of LastWaveNative-Plugins, read from
`raw.githubusercontent.com`. CI writes it; every entry points at a `.lwp` in that repository's `lwp` release.
The app asks for it only on the Skins page, as described above, and sends no account, device or user details with it.

Every download:

- uses HTTPS and only these hosts, redirects included: `github.com`, `raw.githubusercontent.com`,
  `objects.githubusercontent.com`, `release-assets.githubusercontent.com`;
- is at most 32 MB, and must have exactly the listed size and SHA-256, or it is thrown away;
- then goes through the same checks as a zip you import yourself, and must hold the skin with the listed `id`.

The downloaded file is deleted afterwards.

### Updates

The Skins page compares each skin you installed from Online or Samples with the list. When the list has a newer
`version` (dotted numbers, `1.10` is newer than `1.9`), it moves to the top of the page with an **Update** button. **Update all** updates every one you have not
changed in the editor. Updates never happen on their own.
An update keeps your options and settings. If you changed the skin in the editor, the app asks first, because
the update replaces those changes. A skin you imported yourself is never offered an update, even when it has the
same `id` as one in the list.

### Going back

An installed skin with earlier versions in the list shows **Versions**. Pick one to put it on in place of the
current one; your options and settings stay, changes made in the editor are replaced. The app does not offer the
version you left again, only a newer one. The list keeps the last five earlier versions, counted from 23 December 2026.

## Sharing your skin

Add its folder under `skins/` in LastWaveNative-Plugins and open a pull request; CI checks it, builds any code and
publishes the `.lwp`. See that repository's README.

## Bundled samples

The app's built-in samples live in `app/src/main/assets/skins/<id>/` of LastWave-Native, and the same folders are in `skins/` here, named by their `id`. `SampleSkinsTest`
checks that each one parses, keeps all its elements and ships every file it names.
