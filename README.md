# jinsb-tweaks

A [jinsb](https://github.com/34306/jinsb) source with tweaks made by Romashka.

## Tweaks

| tweak | what it does |
| --- | --- |
| Fluidity | SpringBoard app open and close animation speed, live and without a respring |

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

## Layout

```
source.json                       source name, description, icon
icon.png                          source icon
tweaks/Fluidity/package.json      tweak metadata and settings
tweaks/Fluidity/tweak.js          the tweak
tweaks/Fluidity/icon.png          tweak icon
docs/                             built source (repo.json, packages/, icons/)
```

## Build / publish

Build the source folder with jinsb's `tools/make_source.py`:

```sh
python3 /path/to/jinsb/tools/make_source.py . -o docs
```

Host the contents of `docs/` on a web server (GitHub Pages serving `main` from
`/docs` works) and add the address in jinsb's **Sources** tab, then install
**Fluidity** from there and turn it on in the **Tweaks** tab. Open the tweak's
settings to adjust the speeds live.

With GitHub Pages enabled for this repository, the source address is:

```
https://romashkatea.github.io/jinsb-tweaks/
```

## How it works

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
