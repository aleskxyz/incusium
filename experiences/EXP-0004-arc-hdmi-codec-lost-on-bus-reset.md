---
id: EXP-0004
title: Bus reset through the Arc's switch port loses the HDMI codec; a small module blocks it
steps: [05]
tags: [pci:8086:4f92, intel-arc, a310, dg2, hdmi-audio, codec, bus-reset, vfio, qemu, dkms]
environment: {kernel: 7.3.8-zabbly+, incus: 7.7, qemu: 11.1.4, host_os: Debian 13, guest_os: Windows 11 Pro 26300}
status: fixed
confidence: reproduced
applies_if: "Arc HDMI audio (8086:4f92) passed to a VM with its reset methods disabled (EXP-0002); Windows shows the HD Audio controller but no 'HD Audio Driver for Display Audio' child"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
Windows has the HD Audio controller for the Arc, OK, but **no codec** under it: no
"HD Audio Driver for Display Audio", no monitor speaker endpoint. On the host afterwards:
`snd_hda_intel 0000:04:00.0: no codecs found!` until a reboot.

## Cause
With no reset method on the audio function (EXP-0002), QEMU/vfio falls back to a **secondary bus
reset** through the parent switch port (`02:04.0`). That reset wipes the HDMI codec state.
Tested: GPU FLR + audio bus reset → codec gone; GPU bus reset alone isn't the problem.

## Fix / workaround
Stop the kernel from resetting the audio function at all: a tiny module sets
`PCI_DEV_FLAGS_NO_BUS_RESET` on that device ([reference/arc-nobusreset](../reference/arc-nobusreset/),
DKMS, loaded at boot via [modules-load-arc-nobusreset.conf](../reference/host/modules-load-arc-nobusreset.conf),
device list in its `devices=` parameter). Together with the empty `reset_method`, the kernel
refuses every reset of that function. QEMU logs
`vfio: Cannot reset device 0000:04:00.0, no available reset mechanism` and boots normally.

## Evidence
Two VM runs in a row without a host reboot: no freeze, Windows codec + "CU34G2XP" output OK both
times, sound confirmed by ear.

## Caveats
- The codec now survives in the state Windows leaves it, which the host can't use: see
  [EXP-0005](EXP-0005-arc-hdmi-codec-dead-on-host-after-windows.md) for the host side.
- Windows may re-create the audio endpoint with a new name ("… -2"); select it as default once.
- The module must be rebuilt by DKMS for new kernels (automatic with `dkms`).

## Open
A kernel-parameter or Incus-level way to do the same without a module.

## Confirmations
