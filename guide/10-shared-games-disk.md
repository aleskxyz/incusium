# 10 Shared games disk

## Goal
One game library used by Windows and by Linux (Steam + Proton), on one Incus block volume,
never mounted by both at once.

## Applies when / skip when
- Optional: **ask the operator**. It needs both the Windows VM (03) and the desktop container (09),
  plus 07 and 08.
- Without it, skip this step and every games-disk item elsewhere: the `games` devices in the profiles
  (step 08), the games-volume hooks (step 07), the `ntfs3` module (step 01).

## Inputs
| Variable | How to find it |
|---|---|
| Pool space | `incus storage info <pool>`, `sudo lvs` (physical free space, not volume sizes) |
| `<games-vol>` size | library size + headroom |

## Steps
1. **Create the volume and give it to the VM** (desktop profile):
   ```sh
   incus storage volume create <pool> <games-vol> --type=block size=<size>
   incus profile device add <vm>-desktop games disk pool=<pool> source=<games-vol>
   ```
   In Windows: initialise GPT, one NTFS partition, a fixed drive letter. Turn off hibernate and
   Fast Startup (step 11): Linux needs a cleanly closed NTFS.
2. **Expose the NTFS partition to the container.** Incus refuses block volumes on containers,
   so map the partition on the host with dmsetup and pass the mapping as `unix-block`
   ([EXP-0018](../experiences/EXP-0018-block-volume-not-allowed-in-container.md)). Keep the LV active
   and the mapping present with a watcher hook in `stopped.d` and `periodic.d`
   ([60-games-volume](../reference/host/incus-devwatch-hooks/stopped.d/60-games-volume): set `LV`, `PART`, `NAME`;
   LVM only, a ZFS zvol stays present and needs only the mapping)
   ([EXP-0019](../experiences/EXP-0019-lvm-thin-lv-deactivated-after-vm-stop.md)):
   ```sh
   incus profile device add <ct>-desktop games unix-block source=/dev/mapper/games-ntfs path=/dev/games required=false
   ```
3. **Mount inside the container** with a oneshot unit (no udev → no fstab):
   [games-mount.service](../reference/container/games-mount.service): `ntfs3`,
   `uid/gid` of the user (`<uid>`/`<gid>` in the file, from `id <user>`), `windows_names` (no names Windows can't read), `discard`, `noatime`;
   skipped when `/dev/games` is absent (headless).
4. **Steam on both sides**: add the library folder in each Steam (Settings → Storage). In Linux:
   - make `SteamLibrary/steamapps/compatdata` a symlink to `~/.local/share/Steam/steamapps/compatdata`
     once, so Proton prefixes live on ext4 ([EXP-0020](../experiences/EXP-0020-ntfs3-windows-names-breaks-proton-prefix.md));
   - Settings → Compatibility → enable Steam Play for all titles (Proton Experimental).
   Games with anti-cheat may not run under Linux at all (e.g. GTA Online).
5. **Saves and settings** stay per side (Windows `Documents`/`AppData`; Linux inside each Proton
   prefix). Use the game's or Steam's cloud saves to share progress.
6. **Moving the volume later**: move it whole (`incus storage volume move`), never file by file.

## Verify
```sh
ls -l /dev/mapper/games-ntfs                                   # host, any time
incus exec <ct> -- findmnt /home/<user>/Games                  # ntfs3, rw (CT desktop)
incus exec <vm> -- powershell -NoProfile -Command "Get-Disk | select Number,OperationalStatus; Get-Volume | ? DriveLetter"
```

## Rollback
Remove the `games` devices from both profiles, remove the games-volume hooks,
`dmsetup remove games-ntfs`, then `incus storage volume delete <pool> <games-vol>` (data is lost).

## Known experiences
- [EXP-0018](../experiences/EXP-0018-block-volume-not-allowed-in-container.md): check if Incus refuses the block volume on the container
- [EXP-0019](../experiences/EXP-0019-lvm-thin-lv-deactivated-after-vm-stop.md): check if the LV disappears after the VM stops
- [EXP-0020](../experiences/EXP-0020-ntfs3-windows-names-breaks-proton-prefix.md): check if Proton games fail on the NTFS library (`dosdevices/c:`)
- [EXP-0021](../experiences/EXP-0021-windows-disk-offline-policy-after-detach.md): check if Windows shows the disk offline ("Policy")
