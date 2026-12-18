---
id: EXP-0036
title: Inside the VM the Arc shows PCIe 2.5 GT/s x1 and a 16 MB BAR; both are normal
steps: [04]
tags: [pci:8086:56a6, intel-arc, rebar, pcie-link, windows-11]
environment: {qemu: 11.1.4, guest_os: Windows 11 Pro 26300, driver: Intel Arc 32.0.101.9261}
status: info
confidence: observed-once
applies_if: "Arc passed to a VM and tools report a slow link or ReBAR off"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
Windows/WMI reports PCIe 2.5 GT/s x1 and only a 16 MB memory resource; Intel's software may show
Resizable BAR as off.

## Cause
- The x1 2.5 GT/s link is the Arc's internal switch link; the host shows the same. The real link
  is on the switch's upstream port (here 8 GT/s x8).
- WMI doesn't list the 64-bit BAR. Windows' `AllocConfig` for the device has the full 4 GB
  prefetchable BAR (`reg query "HKLM\SYSTEM\CurrentControlSet\Enum\PCI\VEN_8086&DEV_56A6&...\Control" /v AllocConfig`).
- QEMU doesn't expose the ReBAR capability itself, but the BAR is already at full size if the
  host has it (BIOS ReBAR on, `lspci -vvv` shows BAR2 4G).

## Fix / workaround
Nothing to fix.

## Evidence
Arc at 3440×1440 @ 100 Hz, games run.

## Caveats

## Open

## Confirmations
