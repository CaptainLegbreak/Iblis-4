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

## Decoding SNO files

`tools/d4_sno.py` reads any SNO meta file into JSON, field by field. It needs the type definitions from
[DiabloTools/d4data](https://github.com/DiabloTools/d4data) (MIT; the fork of blizzhackers/d4data that is still
rebuilt each patch: commit 8c3caff of 2026-12-01 is 3.3.0.74415, this install's build) and `base/CoreTOC.dat`
(exported with `rustydemon-cli export -p base/CoreTOC.dat`), which names every SNO reference.

```
git clone --depth 1 --filter=blob:none --sparse https://github.com/DiabloTools/d4data.git
git -C d4data sparse-checkout set --no-cone /definitions.json /attributeList.json /json/snoGroups.json /json/snoFileInfo.json
python tools/d4_sno.py --defs d4data --toc out/base/CoreTOC.dat -o json out/base/meta/Quest
```

The tool is a Python port of the reader in d4data's `parse.js`; it uses the definitions as data and runs none of
the repository's code. Checked on 3.3.0.74415: every PlayerClass (9), SkillKit (22), GenericSkillTree (14), Quest
(942, 5,265 phases) and GameBalance (222) file parses. The Warlock skill kit gives 28 active skills and the whole
tree (270 nodes with positions and rewards, 264 connections). The type hashes in the definitions match the
descriptors in `Diablo IV.exe` (QuestDefinition 1053929211), so a new patch can be checked against the exe before
the fork catches up.
