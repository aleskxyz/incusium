---
id: EXP-0023
title: "incus snapshot restore" also restores the instance config of that time, not just the disk
steps: [12]
tags: [incus, snapshot, restore, config, profiles]
environment: {incus: 7.7}
status: info
confidence: reproduced
applies_if: "you restore a snapshot taken before the instance's devices/limits/profiles were changed"
author: original-setup
date: 2026-12-15
contradicts: []
superseded_by: []
---

## Symptom
After restoring the VM to a day-old snapshot, it again had the GPU, USB devices and 56 GiB RAM
**on the instance itself**, although those had since moved into profiles. A headless start
would have grabbed the hardware.

## Cause
Snapshots store the instance config (devices, `limits.*`, `raw.*`) along with the disk.

## Fix / workaround
Before restoring: `incus config show <vm> > before-restore.yaml`. After restoring: diff it
against `incus config show <vm>` (ignore `volatile.*`) and remove or reset what came back
(`incus config device remove`, `incus config unset`).

## Evidence
Diff after the fix was empty.

## Caveats

## Open

## Confirmations
