---
id: EXP-0009
title: "incus restart" of a GPU VM can fail with /dev/vfio/N busy; shut down from inside, then start
steps: [04, 12]
tags: [incus, vfio, restart, race]
environment: {incus: 7.7, qemu: 11.1.4}
status: workaround
confidence: observed-once
applies_if: "incus restart <vm> fails with an error about /dev/vfio/<group> being busy"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
`incus restart win11` failed: the new QEMU could not open `/dev/vfio/2` (busy).

## Cause
Race: the old QEMU process had not released the VFIO group yet.

## Fix / workaround
Restart from inside Windows (Incus keeps the same devices, no stop event), or shut down inside
Windows / `incus stop`, wait until the instance is STOPPED, then `incus start`.

## Evidence
Starting by hand a moment later worked.

## Caveats

## Open
Whether newer Incus versions wait for the group.

## Confirmations
