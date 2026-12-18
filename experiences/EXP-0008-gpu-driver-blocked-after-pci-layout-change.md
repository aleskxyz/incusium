---
id: EXP-0008
title: Adding or removing a PCI device moves the GPU to a new slot; the driver block then stops its reinstall (black screen)
steps: [04]
tags: [any-gpu, windows-11, intel-arc, denydeviceids, pci-slot, qemu, black-screen]
environment: {incus: 7.7, qemu: 11.1.4, guest_os: Windows 11 Pro 26300}
status: workaround
confidence: reproduced
applies_if: "DenyDeviceIDs policy from EXP-0007 is active and you add/remove a PCI or GPU device on the VM"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
After removing the HDMI audio device from the VM, the monitor stayed black. setupapi:
"Installation of device is blocked by policy" (0xE0000248).

## Cause
QEMU assigns PCI slots in device order. A changed device list gives the GPU a new slot, so
Windows sees a new device instance and must install the driver again, which the policy blocks.

## Fix / workaround
Inside Windows (as SYSTEM, e.g. through the Incus agent): set `DenyDeviceIDs` 0 →
`pnputil /remove-device <old instance>` + `pnputil /scan-devices` (the driver is in the store) →
`DenyDeviceIDs` 1.

## Evidence
Arc OK again after the script. Adding the audio device back later moved the GPU again; that time
the driver loaded without a reinstall.

## Caveats
**Any change to the VM's PCI device list may need this again.** Keep the device list stable,
e.g. by putting the GPU devices in a profile and not editing them.

## Open

## Confirmations
