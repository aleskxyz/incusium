---
id: EXP-0003
title: Intel Arc GPU FLR is safe; D3 and Resizable BAR size were not the cause of the freezes
steps: [04]
tags: [pci:8086:56a6, intel-arc, a310, dg2, flr, d3, rebar, rebaruefi, vfio]
environment: {kernel: 7.3.8-zabbly+, incus: 7.7, qemu: 11.1.4, host_os: Debian 13, guest_os: Windows 11 Pro 26300}
status: info
confidence: observed-once
applies_if: "Arc/DG2 GPU passthrough and you are debugging host freezes or considering disable_idle_d3 / ReBAR changes"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
While hunting the host freezes of [EXP-0002](EXP-0002-arc-audio-flr-freezes-host.md), three
other suspects looked plausible.

## Cause
None of them was the cause:

| Suspect | Test | Result |
|---|---|---|
| Card waking from D3hot under vfio-pci | `vfio-pci disable_idle_d3=1` + `power/control=on` (card in D0 all the time) | still froze; option removed later, it fixed nothing |
| ReBAR control reset to 256 MB by a hidden reset while the host maps 4 GB (ReBarUEFI BIOS mod) | read ReBAR control (`setpci -s <gpu> 428.l`) during and after a VM run | stayed 4 GB (`0x0c22`) |
| GPU FLR after Windows used the card | GPU-only FLR with audio unbound | no freeze |

## Fix / workaround
Nothing to change. Keep the GPU's default reset method (`flr bus`).

## Evidence
See the dates in EXP-0002. Latched `DevSta: FatalErr+ UnsupReq+` on the card was seen after
FLR-enabled stops and not after stops without the audio FLR.

## Caveats
`vfio-pci` `disable_idle_d3=1` is harmless but useless here, since the watcher (step 07) gives the
card back to the host driver within seconds.

## Open

## Confirmations
