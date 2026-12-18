---
id: EXP-0006
title: A host daemon that maps the GPU's registers must be stopped before the VM takes the GPU
steps: [01, 04, 07]
tags: [intel-arc, a310, a310ctl, fan-control, resource0, vfio, systemd]
environment: {kernel: 7.3.8-zabbly+, incus: 7.7, host_os: Debian 13}
status: fixed
confidence: reproduced
applies_if: "a host service mmaps the passed GPU (e.g. a fan/power tool reading /sys/bus/pci/devices/<gpu>/resource0): check with lsof or ls -l /proc/*/map_files | grep <gpu>"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
The fan/power control daemon (`a310ctl`, github.com/aleskxyz/a310ctl, installed in step 01) logged "card lost its settings" and re-applied its
config while the card belonged to `vfio-pci`; it was a suspect in an early host freeze. When the
card came back, its settings (fan curve, power limits) were gone, because the VM's FLR resets them.

## Cause
The daemon keeps the GPU's BAR0 (`resource0`) mapped and writes to it on its own schedule.

## Fix / workaround
Watcher hooks ([20-a310ctl-stop](../reference/host/incus-devwatch-hooks/starting.d/20-a310ctl-stop), [50-a310ctl-start](../reference/host/incus-devwatch-hooks/stopped.d/50-a310ctl-start)):
- stop the unit on Incus' **"Starting instance" operation event** of an instance that uses the
  device: before Incus detaches it. The lifecycle event `instance-started` comes too late.
- start it again after the device is back on the host driver (it re-applies its settings).
The unit stays enabled at boot.

## Evidence
Stopped 0.66 s before `vfio-pci 0000:03:00.0` appeared; restarted after the give-back with
"configuration applied".

## Caveats
Any tool that touches the GPU from the host (overclocking, monitoring via MMIO) needs the same.

## Open

## Confirmations
