---
id: EXP-0019
title: Incus deactivates a block volume's LV when the VM stops; re-activate it with lvchange -K for other users
steps: [07, 10]
tags: [incus, lvm, lvm-thin, lvchange, dmsetup, block-volume]
environment: {incus: 7.7, host_os: Debian 13}
status: fixed
confidence: reproduced
applies_if: "a block volume on an LVM pool is also used outside Incus (dmsetup mapping, host mount)"
author: original-setup
date: 2026-12-15
contradicts: []
superseded_by: []
---

## Symptom
After the VM stops, `/dev/incus/custom_default_games.block` is gone, so the partition mapping
for the container can't be created.

## Cause
Incus activates the LV only while an instance uses it. Thin LVs are created with the
"skip activation" flag, so a plain `lvchange -ay` does nothing.

## Fix / workaround
`lvchange -ay -K <vg>/<lv>` (`-K` ignores the skip flag), then recreate the dmsetup mapping.
The watcher hook [60-games-volume](../reference/host/incus-devwatch-hooks/stopped.d/60-games-volume) does this 8 s after a stop and
on its own interval in `periodic.d` (`# period: 5m` in the script).

## Evidence
All 7 profile combinations of step 08: LV and mapping present after each.

## Caveats
Incus then logs "Failed to deactivate LVM logical volume" at VM stop (the mapping holds it): harmless.

## Open

## Confirmations
