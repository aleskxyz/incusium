---
id: EXP-0001
title: Zabbly kernel has Intel IOMMU off by default, so no IOMMU groups without a kernel parameter
steps: [01]
tags: [zabbly, kernel, iommu, vt-d, intel, vfio]
environment: {kernel: 7.3.8-zabbly+, host_os: Debian 13, cpu: i7-8700}
status: fixed
confidence: reproduced
applies_if: "grep CONFIG_INTEL_IOMMU_DEFAULT_ON /boot/config-$(uname -r) prints '# ... is not set' and ls /sys/kernel/iommu_groups | wc -l is 0"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
VT-d is enabled in the BIOS (`DMAR` table present, `dmar0` in dmesg), but
`/sys/kernel/iommu_groups` is empty and VFIO passthrough is impossible.

## Cause
The kernel is built with `# CONFIG_INTEL_IOMMU_DEFAULT_ON is not set`.

## Fix / workaround
Add `intel_iommu=on iommu=pt` to the kernel command line (GRUB: `GRUB_CMDLINE_LINUX_DEFAULT`,
then `update-grub`, reboot). `iommu=pt` keeps host devices in identity mapping, so only devices
given to VMs pay for translation.

## Evidence
After reboot: `DMAR: IOMMU enabled`, default domain `Passthrough`, 12 groups. The discrete GPU,
its audio function, its internal switch ports and the CPU root port share one group, nothing else.

## Caveats
`update-grub` with `os-prober` may also scan Incus volumes and complain; harmless.

## Open

## Confirmations
