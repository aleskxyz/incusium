---
id: EXP-0046
title: With the host's / bind-mounted into the container, Plasma didn't start (host securityfs found under /host)
steps: [09]
tags: [desktop-container, apparmor, dbus, plasmashell, bind-mount, debian, kde]
environment: {host_os: Debian 13, guest_os: Debian 13 container}
status: fixed
confidence: observed-once
applies_if: "the container has the host's root bind-mounted (e.g. lxc.mount.entry = / host none rbind,ro) and Plasma doesn't start"
author: original-setup
date: 2026-11-23
contradicts: []
superseded_by: []
---

## Symptom
After adding a recursive read-only bind of the host's `/` at `/host`, the Plasma desktop didn't start:
D-Bus denied `plasmashell`.

## Cause
The bind included the host's `/sys`, `/proc`, `/dev`, `/run`. libapparmor found the host's read-only securityfs
under `/host`, so an AppArmor profile (in complain mode, from the host) was applied and D-Bus refused plasmashell.
Also, `ro` on an `rbind` applies only to the top mount.

## Fix / workaround
A unit in the container ([ct-host-readonly.service](../reference/container/ct-host-readonly.service)) remounts
`/host` with `ro=recursive` and unmounts `/host/{sys,proc,dev,run}` early at boot.

## Evidence
Plasma started; 23 mounts under `/host`, 0 writable.

## Caveats
Only needed if you want the host's files visible in the container. Without that bind, skip it.

## Open

## Confirmations
