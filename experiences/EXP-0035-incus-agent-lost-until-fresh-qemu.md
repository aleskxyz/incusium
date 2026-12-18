---
id: EXP-0035
title: If the Windows Incus agent dies, it only returns on a fresh QEMU start
steps: [03]
tags: [incus, incus-agent, windows-11, vsock]
environment: {incus: 7.7, guest_os: Windows 11 Pro 26300}
status: info
confidence: observed-once
applies_if: "incus exec <vm> fails with 'VM agent isn't currently running' long after boot"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
The agent was lost (vsock reset) during a stall caused by a Windows Update driver install.

## Cause
The agent's boot task (installed by the documented `install.ps1`) copies the agent from the
`incus-agent` CD and ejects it ~20 s after boot; Incus then removes the CD. The agent is set up again
only when QEMU starts fresh with the CD attached.

## Fix / workaround
Stop and start the VM (a restart inside Windows keeps the same QEMU). Right after a start, wait
~40–60 s before `incus exec`; poll with `incus exec <vm> -- cmd /c ver`.

To see whether Windows itself is up without a viewer (SSH only), take a screenshot of the VM's display through the
Incus API: `curl -s --unix-socket /var/lib/incus/unix.socket "http://x/1.0/instances/<vm>/console?type=vga" -o screen.png`.
The CD is visible in Windows only until the boot task ejects it: to run `install.ps1` again, unregister the
"Incus Agent Setup" task first, then stop and start the VM.

## Evidence

## Caveats

## Open

## Confirmations
- 2026-12-18, original-setup: agent removed completely and reinstalled with the CD's `install.ps1` (as SYSTEM) on Incus 7.7, Windows 11 26300. On the first boot after the install, the agent stopped answering ~1 min after boot (`dial vsock ... connect: connection timed out`) while Windows ran normally (lock screen in the API screenshot, no service crash in the event log). A stop and start fixed it; on the next boot it stayed up for 4 min of polling, and exec, exit codes, OS info, file push/pull and stdin all worked.
