---
id: EXP-0045
title: RPM fails with "cpio: cap_set_file failed" when the container drops setfcap
steps: [09]
tags: [fedora, rpm, dnf, capabilities, setfcap, lxc.cap.drop, kwin]
environment: {host_os: Debian 13, guest_os: Fedora 44 container}
status: fixed
confidence: reproduced
applies_if: "dnf install fails with 'cpio: cap_set_file failed' in a container"
author: original-setup
date: 2026-12-12
contradicts: []
superseded_by: []
---

## Symptom
`dnf install` of `kwin` (and `gst-ptp-helper`, `libksysguard`) fails: "cpio: cap_set_file failed".

## Cause
The container's capability drop list included `setfcap` and `sys_nice` (an `lxc.cap.drop` line in `raw.lxc`
taken from a generic container template); without `setfcap` RPM can't unpack files carrying file
capabilities (`kwin_wayland` has `cap_sys_nice`).

## Fix / workaround
Incus already drops `sys_time sys_module sys_rawio`; in `raw.lxc` drop only
`lxc.cap.drop = mac_admin mac_override`, nothing more
([desktop-container-raw.lxc](../reference/container/desktop-container-raw.lxc)). Check in the container:
`grep CapBnd /proc/1/status`, then `capsh --decode=<value>` must list `cap_setfcap` and `cap_sys_nice`.

## Evidence
The install went through afterwards; KWin runs with its realtime capability.

## Caveats
Check `grep CapBnd /proc/1/status` in the container if a package with file capabilities fails.

## Open

## Confirmations
