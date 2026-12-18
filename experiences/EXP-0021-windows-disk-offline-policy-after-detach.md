---
id: EXP-0021
title: Windows sets a data disk offline ("Policy") after other disks are detached or the volume is moved
steps: [10, 11]
tags: [windows-11, disk, offline, san-policy, qemu, virtio-scsi]
environment: {incus: 7.7, guest_os: Windows 11 Pro 26300}
status: fixed
confidence: reproduced
applies_if: "Get-Disk shows a data disk OperationalStatus Offline, OfflineReason Policy"
author: original-setup
date: 2026-12-15
contradicts: []
superseded_by: []
---

## Symptom
After detaching two disks (one had been set offline before) and later after moving the games
volume to another pool, the games disk was offline in Windows. SAN policy was `OnlineAll`.

## Cause
QEMU disks look alike to Windows; a disk that takes over the identity (number/serial slot) of a
disk that was offline inherits the offline state.

## Fix / workaround
`Set-Disk -Number <n> -IsOffline $false` once (persists). Then check its drive letter.
Prevention: detach disks without setting them offline in Windows first.

## Evidence
Stayed online across later restarts.

## Caveats
After a snapshot restore the letter may change as well (see EXP-0023).

## Open

## Confirmations
