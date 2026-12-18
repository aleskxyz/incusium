---
id: EXP-0013
title: A USB device that re-enumerates while the VM is starting is not hot-plugged by Incus; cycle its port
steps: [06, 07]
tags: [usb, incus, hotplug, port-disable, bluetooth, re-enumerate]
environment: {kernel: 7.3.8-zabbly+, incus: 7.7}
status: fixed
confidence: reproduced
applies_if: "a passed USB device is present on the host bus after the VM started but not in the VM, and no process holds its /dev/bus/usb node"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
The Bluetooth chip (after its bootloader reset, EXP-0012) dropped off the bus around QEMU's first
USB reset and came back, but never reached Windows.

## Cause
Incus does not hot-plug a device that (re)appears while the instance is still in "starting".

## Fix / workaround
After `instance-started`, at +3 s and +15 s, the watcher cycles the hub port
(`/sys/bus/usb/devices/usbN-portM/disable` 1 → 0) of every USB device configured for that VM that
no process holds. It remembers the ports, so this also works when the device is gone from the bus.
Toggling `authorized` is **not** enough: it keeps the device number and sends no new-device event.

## Evidence
Every later start: chip cycled once, Incus hot-plugged it, Windows Bluetooth OK.

## Caveats
Only for VMs; only for devices the VM is configured to have (see EXP-0017 for a related bug).

## Open

## Confirmations
