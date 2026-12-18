---
id: EXP-0002
title: FLR of the Intel Arc HDMI audio function after a Windows session freezes the host
steps: [04, 05]
tags: [pci:8086:4f92, pci:8086:56a6, intel-arc, a310, dg2, flr, reset, vfio, host-freeze]
environment: {kernel: 7.3.8-zabbly+, incus: 7.7, qemu: 11.1.4, host_os: Debian 13, guest_os: Windows 11 Pro 26300, driver: Intel Arc 32.0.101.9261}
status: fixed
confidence: reproduced
applies_if: "lspci -nn shows 8086:4f92 (Arc HDMI audio) and you pass it to a VM"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
The first VM start after a host boot works. Restarting or starting the VM again after Windows
used the card **freezes the host hard**: no panic, no pstore, no MCE/AER, journal just ends.
Power cycle needed. Happened 4 times.

## Cause
The common factor of every freeze was an FLR (function-level reset) of the HDMI audio function
`04:00.0` after the Windows Intel driver had used the card. Proven by isolation: with the GPU on
the host driver and the audio unbound, `echo 1 > /sys/bus/pci/devices/0000:04:00.0/reset` froze
the host by itself.

Ruled out along the way (see [EXP-0003](EXP-0003-arc-gpu-flr-safe-d3-and-rebar-ruled-out.md)):
D3 power state, Resizable BAR size, GPU FLR.

## Fix / workaround
Disable all reset methods of the audio function only. The GPU keeps its default `flr bus`.

[reference/host/90-arc-no-reset.rules](../reference/host/90-arc-no-reset.rules), installed to `/etc/udev/rules.d/`
(applies at the next boot or `udevadm trigger -s pci`):
```
ACTION=="add", SUBSYSTEM=="pci", KERNEL=="0000:04:00.0", RUN+="/bin/sh -c 'echo > /sys/bus/pci/devices/%k/reset_method'"
```
Note: `ATTR{reset_method}=""` does **not** work: it is a 0-byte write the kernel ignores.

QEMU then falls back to a bus reset through the parent port, which loses the HDMI codec:
see [EXP-0004](EXP-0004-arc-hdmi-codec-lost-on-bus-reset.md) for the second half of the fix.

## Evidence
- Freezes at 21:00, 22:09, 23:03 (each a VM start after a Windows session, FLR enabled).
- 23:17: second start in a row with reset methods disabled: no freeze.
- 23:32: audio FLR alone, host driver setup, no VM: freeze.
- 23:47: GPU FLR alone after a Windows session: no freeze.
- Check after every boot: `cat /sys/bus/pci/devices/0000:04:00.0/reset_method` → empty line;
  dmesg: "All device reset methods disabled by user".

## Caveats
Do **not** test resets by hand on a host with unsaved work. Other Arc/DG2 boards may differ.

## Open
Whether other DG2 cards (A380, A750, A770) behave the same.

## Confirmations
