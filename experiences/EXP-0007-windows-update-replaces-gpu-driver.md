---
id: EXP-0007
title: Windows Update installs its own (old) GPU driver - seen with Intel Arc; block it per device with DenyDeviceIDs
steps: [04, 11]
tags: [any-gpu, windows-11, windows-update, intel-arc, pci:8086:56a6, pci:8086:4f92, driver, group-policy]
environment: {guest_os: Windows 11 Pro 26300, driver: Intel Arc 31.0.101.5522 (WU) / 32.0.101.9261 (Intel)}
status: fixed
confidence: reproduced
applies_if: "Windows VM with a passed-through GPU whose vendor driver you install by hand"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
Minutes after first boot with the GPU, Windows Update installed Intel Arc driver
31.0.101.5522 (May 2024) and Intel extras (Graphics Command Center and others). The install
coincided with the Incus agent dying and the VM stalling.

## Cause
Windows Update offers drivers for every new PCI device.

## Fix / workaround
Block only the GPU's device IDs (other devices keep getting drivers from Windows Update):

`HKLM\SOFTWARE\Policies\Microsoft\Windows\DeviceInstall\Restrictions`

| Value | Data |
|---|---|
| `DenyDeviceIDs` | 1 |
| `DenyDeviceIDsRetroactive` | 0 (already installed driver stays) |
| `AllowAdminInstall` | 1 |
| `DenyDeviceIDs\1` | `PCI\VEN_8086&DEV_56A6` (GPU) |
| `DenyDeviceIDs\2` | `PCI\VEN_8086&DEV_4F92` (HDMI audio) |

Install the vendor driver by hand; if the installer is refused, set `DenyDeviceIDs` to 0,
install, set it back to 1. To remove a WU driver bundle: `pnputil /delete-driver <oem.inf> /uninstall`
for each package (also needs `DenyDeviceIDs` 0 for the duration, because uninstall installs a fallback).

A general block (`ExcludeWUDriversInQualityUpdate=1`) was tried first and dropped: it blocks
drivers for every device.

## Evidence
After the policy, Windows Update lists the Intel display update as failed (expected); the hand-installed
driver stays.

## Caveats
See [EXP-0008](EXP-0008-gpu-driver-blocked-after-pci-layout-change.md): the policy also blocks the
reinstall Windows does when the GPU moves to another virtual PCI slot.

## Open

## Confirmations
