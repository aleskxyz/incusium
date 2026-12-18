---
id: EXP-0018
title: Incus refuses custom block volumes in containers; map the NTFS partition with dmsetup and pass it as unix-block
steps: [10]
tags: [incus, block-volume, container, dmsetup, lvm, ntfs, unix-block]
environment: {incus: 7.7, host_os: Debian 13}
status: workaround
confidence: reproduced
applies_if: "incus config device add <container> ... pool=<pool> source=<block volume> fails with 'Custom block volumes cannot be used on containers'"
author: original-setup
date: 2026-12-15
contradicts: []
superseded_by: []
---

## Symptom
`Custom block volumes cannot be used on containers`.

## Cause
By design: Incus only attaches block volumes to VMs.

## Fix / workaround
1. On the host, map the partition inside the volume (here GPT partition 2, the NTFS) to its own
   device: `dmsetup create games-ntfs --table "0 <sectors> linear <lv path> <start sector>"`
   (start and size from `sfdisk -J <lv path>`).
2. Give the container `unix-block source=/dev/mapper/games-ntfs path=/dev/games required=false`
   (in its desktop profile).
3. Inside the container, mount it with a oneshot unit guarded by `ConditionPathExists=/dev/games`
   ([games-mount.service](../reference/container/games-mount.service)); fstab doesn't work without udev.
4. Keep the LV active and the mapping in place: see [EXP-0019](EXP-0019-lvm-thin-lv-deactivated-after-vm-stop.md).

## Evidence
Container start: `/dev/games` present, mounted rw, game files visible, write test OK.

## Caveats
**Never run both users at once**: NTFS mounted by the container and the VM at the same time
corrupts it. Incus doesn't know about the sharing (the volume stays `security.shared=false`),
so nothing stops you; profiles and start order (step 08) must.

## Open

## Confirmations
