# jinsb-tweaks

Source name: **Romashka tweaks**

A [jinsb](https://github.com/34306/jinsb) source for tweaks by Romashka. The
built source is published with GitHub Pages:

```
https://romashkatea.github.io/jinsb-tweaks/
```

Add that full address in jinsb's **Sources** tab. (The bare
`romashkatea.github.io` host is not a jinsb source and will fail to load.)

## Tweaks

| tweak | section | what it does |
| --- | --- | --- |
| [Fluidity](tweaks/Fluidity) | Animations | SpringBoard app open and close animation speed, live and without a respring |

### Fluidity

Fluidity runs inside SpringBoard and edits the same
`SBFluidSwitcherAnimationSettings` response values as the standalone
[Fluidity](https://github.com/RomashkaTea/Fluidity) app, with the same key
lists and speed semantics. It needs no kernel exploit and no respring.

- **Open animation speed** and **Close animation speed**: `0.25x`–`2.00x`,
  default `0.70x`. `1.00x` is stock; lower values make app open/close
  animations slower and smoother, higher values make them faster.
- **Sync Home Screen & Wallpaper**: also scales the home screen/wallpaper
  response values using the average of the open and close speeds.

## Repository layout

```
source.json                       source name, description, icon
icon.png                          source icon
tweaks/<Name>/package.json        tweak metadata and settings
tweaks/<Name>/tweak.js            the tweak script
tweaks/<Name>/icon.png            optional tweak icon
scripts/build_source.py           builds docs/ from tweaks/
template/                         starter package.json and tweak.js
Makefile                          make build / make check
docs/                             built jinsb source (committed; served by Pages)
```

`docs/` is the generated output and the only folder jinsb reads:

```
docs/repo.json
docs/icon.png
docs/packages/<id>-<version>.json
docs/icons/<id>.png
```

## Adding a tweak

1. Copy the starter folder and rename it:

   ```sh
   cp -R template tweaks/MyTweak
   ```

2. Edit `tweaks/MyTweak/package.json`: give it a unique `id`, `name`,
   `version`, `description`, and any `prefs` rows. Edit
   `tweaks/MyTweak/tweak.js` to add the tweak. Drop in an `icon.png` (180×180)
   if you want one.
3. Rebuild the published source:

   ```sh
   make build
   ```

   Use `make check` in CI or before committing to verify `docs/` matches the
   source folders.
4. Commit and push both the tweak folder and `docs/`. GitHub Pages serves
   `main /docs`, so jinsb sees the new tweak after refreshing the source in the
   **Sources** tab.

See jinsb's
[source template README](https://github.com/34306/jinsb/blob/main/source_template/README.md)
for the script API, `package.json` fields, and app tweaks.

## Building manually

`scripts/build_source.py` is self-contained (Python 3 standard library only)
and writes the same format as jinsb's `tools/make_source.py`:

```sh
python3 scripts/build_source.py             # rebuild docs/
python3 scripts/build_source.py --check     # fail if docs/ is stale
python3 scripts/build_source.py --out DIR   # write somewhere else
```

## How Fluidity works

`tweaks/Fluidity/tweak.js` obtains SpringBoard's animation settings with the
same path the Fluidity app uses through RemoteCall:

```
SBAppSwitcherDomain.rootSettings() -> valueForKey("animationSettings")
```

For every listed sub-setting it reads `<setting>.response` with KVC, divides it
by the chosen speed, and writes it back with `setValue:forKeyPath:`. A
3-second timer re-asserts the values if SpringBoard resets them. The stock
response values are remembered per tweak in a small `NSUserDefaults` suite in
SpringBoard, so changing the sliders or starting the script again in the same
SpringBoard session is absolute and never compounds; if the remembered values
no longer match SpringBoard (for example after an iOS update), they are
captured again. Turning the tweak off restores the stock values.

## License

GPL-3.0. See [`LICENSE`](LICENSE).
