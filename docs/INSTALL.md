# The surveyed install

Surveyed read-only on 2026-12-09.

| | |
|---|---|
| Version | 3.3.0.74415 (`.build.info`, product `fenris`, CDN path `tpr/fenris`) |
| Distribution | Battle.net |
| Data | `Data/` 161 GB: `config/`, `data/` (`*.idx` indices and `data.NNN` archives), `ecache/`, `fenris/`, `indices/` |
| Client | `Diablo IV.exe` (57.9 MB) with `diablo_iv_loader.dll` (37.5 MB) |
| Encryption | `.build.info` has a `KeyRing` entry: part of the data is encrypted with keys the install provides |

Rusty Demon's notes for the Battle.net layout: `.build.info`, `data.NNN` archives, `*.idx` index files, an
`encoding` file, BLTE-wrapped VFS roots and a 30-byte data header.

## Extracting

Build the exporter (Linux, Rust 1.95 or newer):

```
sh tools/build_rustydemon_cli.sh
```

Check that it can open the install, then export by folder, file or glob into a folder outside the repository.
Diablo IV's TVFS roots carry their own paths, so no listfile is needed:

```
rustydemon-cli probe  --archive "/path/to/Diablo IV"
rustydemon-cli export --archive "/path/to/Diablo IV" --path "<folder, file or glob>" --output /path/to/out
```

`--product fenris` overrides the product when it isn't detected from `.build.info`.

Keys, where needed, go in a wowdev-format `tact.keys` file passed with `--tact-keys`.

## What has been exported

`rustydemon-cli probe` passes on the install (2,737,924 entries; 1,681,146 named, all under `base/`).
`base/meta` has 640,047 SNO files in D3-style groups (`Power`, `Actor`, `Appearance`, `Anim`, `Item`, `Affix`,
`GameBalance`, `PlayerClass`, `SkillKit`, `GenericSkillTree`, `ParagonNode`, ...). Every SNO file starts with
`0xDEADBEEF`, then the SNO id at 0x10; the bodies are typed structures without strings.

| Group | Files | Note |
|---|---:|---|
| PlayerClass | 9 | the eight classes plus `Axe Bad Data` |
| SkillKit | 22 | classes, mercenaries and Warplans |
| GenericSkillTree | 14 | |
| GameBalance | 222 | |
| Power | 10,321 | 10,309 exported (12 errors, probably entries encrypted with keys the install doesn't hold) |

No language folder or `StringList` group appears in the TVFS names, so player-facing text has not been found yet.

Powers' script formulas:

```
python tools/d4_pow.py /path/to/out/base/meta/Power D4_powers
```
