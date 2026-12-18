---
id: EXP-0011
title: USB devices come back to the host without drivers after the VM stops (QEMU crashes in spice on exit)
steps: [06, 07]
tags: [usb, qemu, spice, libspice-server, segfault, keyboard, mouse]
environment: {incus: 7.7, qemu: 11.1.4, libspice-server: 0.14.3}
status: fixed
confidence: reproduced
applies_if: "after a VM stop, lsusb lists the passed devices but their interfaces have no driver (ls /sys/bus/usb/devices/<port>:1.0/driver missing)"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
After a Windows shutdown the host keyboard and mouse were dead: receivers present on the bus,
no interface drivers.

## Cause
QEMU segfaults on every VM shutdown in `libspice-server.so.1.14.3` (after
`spice_server_remove_interface: VD_INTERFACE_REMOVING unsupported`), after Windows is off, so it
never re-attaches the kernel drivers to the USB devices it held.

## Fix / workaround
Re-enumerate free configured USB devices that have no driver. By hand: write 0 then 1 to
`/sys/bus/usb/devices/<port>/authorized`. Automated by the watcher (step 07).

## Evidence
Test: unbound all interface drivers of a receiver (as after the crash) → watcher re-enumerated it →
4 interface drivers and 6 input nodes back.

## Caveats
Keep a way into the host that doesn't depend on those devices (SSH) while testing.

## Open
The QEMU/spice crash itself.

## Confirmations
