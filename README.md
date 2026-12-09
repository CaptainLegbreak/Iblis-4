# Iblis-4

Offline research on **Diablo IV**, for bringing its classes, skills and zones into the Iblis projects.

There is no public decompilation of Diablo IV, and a client one would not give a playable game: combat, loot and
progression run on Blizzard's servers. So, as with [Iblis-Immortal](https://github.com/CaptainLegbreak/Iblis-Immortal),
the goal is the client's **data and design**: skill definitions (`.pow`), data tables and, later, models and
animations, read from an installed copy. Content is then rebuilt in the Iblis projects from these specs; no
Blizzard code is reused.

This repository is public: it holds tools and notes only. Game files, extracted data and art never go in it.

## Status

| Piece | State |
|---|---|
| Install surveyed | Diablo IV 3.3.0.74415, Battle.net CASC, 161 GB, 2,737,924 files ([docs/INSTALL.md](docs/INSTALL.md)) |
| Classes found | Barbarian, Druid, Necromancer, Paladin, Rogue, Sorcerer, Spiritborn, Warlock |
| Extractor | `rustydemon-cli`, built from source by `tools/build_rustydemon_cli.sh` |
| Skill data (`.pow`) | Script formulas for all 10,309 powers (50,655 formulas) with `tools/d4_pow.py` |
| Classes, skill kits, skill trees, balance tables | Exported; SNO structures not decoded yet |
| Models | Not started |

## Plan

1. Extract the skill (`.pow`) and class data with `rustydemon-cli`, into a local folder outside git. Done for
   PlayerClass, SkillKit, GenericSkillTree, GameBalance and Power; `tools/d4_pow.py` exports every power's
   formulas to JSON and CSV.
2. Decode the SNO formats. Diablo IV uses the same SNO and CoreTOC asset system as Diablo III, so the Diablo III
   research (CASC, SNO catalogues, CoreTOC) carries over.
3. Build per-class skill sheets in the same shape as Iblis-Immortal's, so the three games' classes can be compared.

## Prior work

- [Rusty Demon](https://github.com/HoldMyBeer-gg/rustydemon): CASC browser and headless exporter with Diablo IV
  support (Battle.net and Steam layouts, `.pow`, `.tex`, `.vid`).
- [blizzhackers/d4data](https://github.com/blizzhackers/d4data): game data parsed to JSON (archived July 2024).
- WiseOwl.Casc.Diablo4 (NuGet): .NET reader for SNOs by ID and CoreTOC names.

## Rules

- Use your own installed copy, offline. Don't run, hook or modify the live game.
- Nothing from the game goes in git: no game files, extracted data, keys or art.
