---
id: EXP-0020
title: Proton can't create its prefix on an NTFS library mounted with windows_names; link compatdata to the Linux home
steps: [10]
tags: [steam, proton, ntfs3, windows_names, compatdata, linux]
environment: {host_os: Debian 13, guest_os: Fedora 44 container, steam: Proton Experimental}
status: fixed
confidence: reproduced
applies_if: "Steam game on an NTFS library fails; console-linux.txt shows OSError: [Errno 22] Invalid argument ... dosdevices/c:"
author: original-setup
date: 2026-12-15
contradicts: []
superseded_by: []
---

## Symptom
The game does nothing when started. `~/.local/share/Steam/logs/console-linux.txt`:
`OSError: [Errno 22] Invalid argument: '../drive_c' -> '.../steamapps/compatdata/<appid>/pfx//dosdevices/c:'`

## Cause
Proton puts the game's Wine prefix in `compatdata/<appid>` of the game's library. The prefix needs
a symlink named `c:`. The NTFS is mounted with `ntfs3 windows_names` (to keep it clean for Windows),
which rejects `:` in names.

## Fix / workaround
Once per library: replace `SteamLibrary/steamapps/compatdata` on the NTFS disk with a symlink to
`~/.local/share/Steam/steamapps/compatdata` (Linux home). Every game's prefix then lives on ext4;
Windows Steam ignores `compatdata`. Delete the half-created `compatdata/<appid>` first.
Steam Play for all titles: Settings → Compatibility, or `CompatToolMapping` `"0"` =
`proton_experimental` in `config.vdf` (only while Steam is closed).

## Evidence
Link in place; Steam re-reads it at start. With the link, the game's prefix is created and the
game runs (confirmed by the operator).

## Caveats
The prefixes (game settings, saves of non-cloud games) are now in the container's home, not on
the shared disk. A per-game alternative is the launch option
`STEAM_COMPAT_DATA_PATH=<home path>/compatdata/<appid> %command%`.

## Open

## Confirmations
- 2026-12-17, original-setup: confirmed on the same machine (Fedora 44 container, Proton Experimental): game starts and runs with `compatdata` linked.
