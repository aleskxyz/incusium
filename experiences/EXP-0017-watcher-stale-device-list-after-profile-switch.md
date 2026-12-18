---
id: EXP-0017
title: The device watcher used a stale device list after a profile switch and treated a headless VM as desktop
steps: [07, 08]
tags: [incus-devwatch, profiles, headless, cache, bluetooth, usb]
environment: {incus: 7.7}
status: fixed
confidence: reproduced
applies_if: "you run a watcher like reference/host/incus-devwatch and switch instance profiles"
author: original-setup
date: 2026-12-15
contradicts: []
superseded_by: []
---

## Symptom
Starting the Windows VM with its **headless** profile (no devices), the host still lost Bluetooth,
USB ports were cycled, and Incus hot-plugged USB devices into the headless VM.

## Cause
The watcher reacted to "Starting instance" with the device list from its last periodic sweep,
taken while the desktop profile was still assigned.

## Fix / workaround
Re-read the instance's `expanded_devices` at every event. First fixed with a `refresh()` in the old
watcher; the hook-based watcher ([step 07](../guide/07-device-watcher.md)) reads them from Incus for each
event and passes them to the hooks (`INCUS_PCI`, `INCUS_USB`), so it can't recur there.

## Evidence
Retest of the same order: host kept `btusb`/`hci0`, the headless VM got no USB devices.
Hook-based watcher, 2026-12-17: desktop/headless combinations in both orders, same result.

## Caveats
Any tool that caches Incus config must refresh on lifecycle/operation events.

## Open

## Confirmations
