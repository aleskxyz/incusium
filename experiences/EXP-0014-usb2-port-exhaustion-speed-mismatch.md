---
id: EXP-0014
title: Incus' xHCI has 8 USB2 ports; with many devices a high-speed one lands on a full-speed hub ("speed mismatch")
steps: [06]
tags: [usb, qemu-xhci, incus, raw.qemu.conf, webcam, speed-mismatch, fdset]
environment: {incus: 7.7, qemu: 11.1.4}
status: fixed
confidence: reproduced
applies_if: "qemu.log of the VM shows 'Warning: speed mismatch' or start fails with 'failed to open host usb device /dev/fdset/N' and the VM has 6+ USB devices"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
Restart inside Windows failed: `failed to open host usb device /dev/fdset/8`, VM left stopped.
`qemu.log`: "Warning: speed mismatch" (it is the error).

## Cause
Incus' `qemu-xhci` has `p2 = 8` USB2 ports; 3 are taken by the console's SPICE usb-redir
channels. With 6 passthrough devices the 9th goes onto a QEMU-made **full-speed** hub; a
high-speed device (the webcam) is refused there. Which device lands there depends on the add order
(cold start vs restart/hot-add). USB3 ports (`p3`) don't help for USB2 devices.

## Fix / workaround
Raise the USB2 port count to the xHCI maximum (only while stopped):
```
incus config set <vm> raw.qemu.conf='[device "qemu_usb"]
p2 = "15"'
```

## Evidence
Cold start and restart inside Windows: no speed mismatch, all devices OK.

## Caveats
`raw.qemu.conf` overrides are Incus-version specific; check the device name in
`/run/incus/<vm>/qemu.conf` (or `incus info --show-log`) if it changes.

## Open

## Confirmations
