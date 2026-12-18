---
id: EXP-0005
title: After Windows used the Arc, the host's HDMI codec doesn't answer until bit 0 of HSW_AUD_CHICKENBIT is cleared
steps: [05, 07]
tags: [pci:8086:56a6, pci:8086:4f92, intel-arc, a310, dg2, hdmi-audio, codec, i915, snd_hda_intel, mmio]
environment: {kernel: 7.3.8-zabbly+, incus: 7.7, host_os: Debian 13, guest_os: Windows 11 Pro 26300, driver: Intel Arc 32.0.101.9261}
status: fixed
confidence: reproduced
applies_if: "Arc GPU back on i915 after a Windows session, and binding snd_hda_intel gives 'Codec #2 probe error' or 'no codecs found'"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
After the VM stops and the GPU is back on `i915`, binding the HDMI audio on the host fails:
first bind `azx_get_response timeout ... last cmd=0x200f0000` → `Codec #2 probe error`, later
binds `no codecs found!`. Worse: a failed host bind also kills the codec for the **next** VM run.

## Cause
Windows leaves bits 14 and 0 set in the display engine register `HSW_AUD_CHICKENBIT`
(GPU MMIO `0x65f10`, BAR0): fresh boot `0xc0000000`, after Windows `0xc0004001`. `i915` never
clears them. Bit 0 keeps the codec from answering. Found by diffing registers between a fresh
boot and the state Windows left ([reference/diagnostics](../reference/diagnostics/): `gpuregs.py`,
`hdaregs.py`).

## Fix / workaround
Clear bit 0 (bit 14 can't be cleared by writing, harmless) **before** the host binds the audio:
[audchicken.py](../reference/diagnostics/audchicken.py) `clear`, automated by the watcher hook [10-arc-giveback](../reference/host/incus-devwatch-hooks/stopped.d/10-arc-giveback):
clear before binding the GPU, bind GPU then audio, clear again, check the codec.

## Evidence
1. Stuck codec → clear → bind: "Intel DG2 HDMI" back, no reboot.
2. VM start after the host used the codec → Windows codec OK.
3. VM stop → watcher → `MMIO 0x65f10 0xc0004001 -> 0xc0004000` → host codec OK.
Repeated in every later cycle. A forced VM stop doesn't set the bit (Windows sets it during its
own shutdown).

## Caveats
Register offset and bits are for DG2 (Arc A-series). Writing MMIO of the wrong device or offset
can hang the machine: check `lspci -nn` first.

## Open
Approaches that did **not** work: a Windows shutdown script disabling the audio device
(`Disable-PnpDevice` fails during shutdown with "Generic failure"); holding the audio unbound
from boot (first bind after a VM run then fails too).

## Confirmations
