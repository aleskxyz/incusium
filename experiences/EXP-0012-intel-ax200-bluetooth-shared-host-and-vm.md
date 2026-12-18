---
id: EXP-0012
title: Intel AX200 Bluetooth for both host and Windows VM - reset to bootloader before the VM takes it
steps: [06, 07]
tags: [usb:8087:0029, intel-ax200, bluetooth, btusb, btintel, ibtusb, windows-11, code-10, udev]
environment: {kernel: 7.3.8-zabbly+, incus: 7.7, host_os: Debian 13, guest_os: Windows 11 Pro 26300, driver: Intel Bluetooth 23.90.0.8 / 24.10.0.4}
status: fixed
confidence: reproduced
applies_if: "lsusb shows 8087:0029 (or another Intel Bluetooth handled by btintel) and you pass it to a VM"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
1. VM start fails: `failed to open host usb device /dev/fdset/8`: after QEMU's USB reset the
   host's `btusb` grabbed the chip again.
2. With `btusb` unloaded, Windows' Intel driver fails: **Code 10, 0xC0000001**.

## Cause
1. udev auto-loads `btusb` whenever the chip re-enumerates. A `/run/modprobe.d` blacklist is
   ignored (udevd doesn't re-read it).
2. The chip still runs the firmware the host loaded at boot; the Windows driver expects to load
   its own. Forcing the generic Windows driver failed (error 259).

## Fix / workaround
Before the VM gets the chip (watcher hook [30-bluetooth-to-vm](../reference/host/incus-devwatch-hooks/starting.d/30-bluetooth-to-vm)):
1. create the flag `/run/incus-devwatch-btusb-off`; a udev rule clears `MODALIAS` for the chip
   while it exists ([79-incus-devwatch-btusb.rules](../reference/host/79-incus-devwatch-btusb.rules),
   must sort before `80-drivers.rules`);
2. `modprobe -r btusb`;
3. reset the chip into its bootloader: Intel HCI command `0xfc01` over usbfs, as the kernel's
   `btintel_reset_to_bootloader()` ([ibt-bootloader](../reference/host/ibt-bootloader), installed as
   `/usr/local/sbin/ibt-bootloader`; the rule goes to `/etc/udev/rules.d/`).
After the VM ([30-bluetooth-to-host](../reference/host/incus-devwatch-hooks/stopped.d/30-bluetooth-to-host)): remove the flag, `modprobe btusb`. The host driver accepts the firmware Windows
loaded ("Firmware already loaded").

The chip drops off the bus while resetting; see
[EXP-0013](EXP-0013-usb-device-reenumerates-during-vm-start.md) for getting it into the VM anyway.

## Evidence
Fully automatic cycle: host `hci0` after stop; on start one reset, no host Bluetooth messages,
Windows Bluetooth OK. Later also with Windows driver 24.10.0.4 (once Code 10 0xC000009E after
the update reboot, fixed by `pnputil /restart-device`, not seen again).

## Caveats
- Wi-Fi (PCIe part of the AX200) stays on the host; only the USB Bluetooth part moves.
- `btusb` unloads for **all** Bluetooth adapters of the host while the VM runs.
- Pairings are separate on host and Windows; a device paired to both must be re-paired when switching.

## Open
Other Intel Bluetooth generations (AX201/AX210/BE200) likely need the same; untested.

## Confirmations
