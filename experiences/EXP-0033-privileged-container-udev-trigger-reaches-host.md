---
id: EXP-0033
title: A privileged desktop container's udevadm trigger re-runs "add" handling for the host's devices
steps: [09]
tags: [container, privileged, udev, lvm, autoactivation]
environment: {incus: 7.7, guest_os: Fedora 44 container}
status: info
confidence: observed-once
applies_if: "privileged container with host /sys and udev inside"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
At the container's start the host logged LVM autoactivation, host udev rules and logind input
rescans for all devices.

## Cause
The container's `systemd-udev-trigger` writes `uevent` files in the shared `/sys`.

## Fix / workaround
None needed so far. Keep host udev rules idempotent (they will run again at container start).

## Evidence

## Caveats

## Open

## Confirmations
