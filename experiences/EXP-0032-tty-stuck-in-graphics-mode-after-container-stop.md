---
id: EXP-0032
title: After a desktop container stops, a VT can stay in graphics mode and chvt hangs
steps: [09]
tags: [container, desktop, tty, chvt, kdsetmode, sddm]
environment: {kernel: 7.3.8-zabbly+, incus: 7.7}
status: workaround
confidence: observed-once
applies_if: "after stopping the desktop container, Ctrl+Alt+F1 does nothing and 'chvt 1' never returns"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
Screen stuck on the dead session's VT; `chvt 1` waits forever.

## Cause
The display server died with the container without restoring text mode (`KD_GRAPHICS`); the kernel
ignores switches away from a graphics-mode VT in auto mode.

## Fix / workaround
Over SSH: `sudo python3 -c 'import fcntl,os;[fcntl.ioctl(os.open(f"/dev/tty{n}",os.O_RDWR|os.O_NOCTTY),0x4B3A,0) for n in (2,3,4,5)]'; sudo chvt 1`
(`KDSETMODE KD_TEXT`). A plain `incus stop` later left the VTs in text mode in tests, so this is
only needed when it happens.

## Evidence

## Caveats

## Open

## Confirmations
