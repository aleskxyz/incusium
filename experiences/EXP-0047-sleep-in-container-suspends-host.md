---
id: EXP-0047
title: Sleep in a privileged desktop container suspends the whole host; disable it in the container too
steps: [01, 09]
tags: [sleep, suspend, logind, desktop-container, kde, powerdevil]
environment: {host_os: Debian 13, guest_os: "Debian 13 / Fedora 44 containers", cpu: i7-8700}
status: fixed
confidence: reproduced
applies_if: "a privileged desktop container with sys:rw shows Sleep/Suspend in its desktop"
author: original-setup
date: 2026-11-24
contradicts: []
superseded_by: []
---

## Symptom
Sleep in KDE (or PowerDevil's idle action) would write `/sys/power/state` and suspend the host and every guest.
On this machine a host suspend never resumed: the journal ends at `PM: suspend entry (deep)`, the host
cold-booted ~30 s later.

## Cause
The container shares the host kernel and, privileged with `sys:rw`, can write `/sys/power/state`.

## Fix / workaround
Host: mask the sleep targets (step 01). Container: [ct-sleep-90-no-sleep.conf](../reference/container/ct-sleep-90-no-sleep.conf)
→ `/etc/systemd/sleep.conf.d/90-no-sleep.conf` and mask `sleep.target suspend.target hibernate.target hybrid-sleep.target suspend-then-hibernate.target`.

## Evidence
logind reports `CanSuspend`=no (and the other Can* = no); Plasma hides Sleep/Hibernate after the next login.
Shutdown/Restart in KDE only stop/restart the container.

## Caveats
A container has no kernel of its own to hibernate.

## Open

## Confirmations
