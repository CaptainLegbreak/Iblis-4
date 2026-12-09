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
