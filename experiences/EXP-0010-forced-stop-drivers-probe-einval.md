---
id: EXP-0010
title: After a forced VM stop, drivers_probe for the GPU fails with EINVAL for a while; retry
steps: [07]
tags: [incus, vfio, drivers_probe, force-stop, i915]
environment: {kernel: 7.3.8-zabbly+, incus: 7.7}
status: fixed
confidence: reproduced
applies_if: "Incus log or watcher shows 'Failed probing device ... via /sys/bus/pci/drivers_probe: invalid argument'"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
After `incus stop --force`, the GPU and its audio stayed without a host driver.
Incus logs `Failed probing device "0000:03:00.0" via "/sys/bus/pci/drivers_probe": invalid argument`
(also seen on normal stops: Incus' own give-back to the host fails, the card stays on vfio-pci).

## Cause
Incus is still cleaning up right after the kill; the probe is refused. A minute later it works.

## Fix / workaround
The watcher ([incus-devwatch](../reference/host/incus-devwatch)) clears `driver_override`,
unbinds from vfio-pci and retries `drivers_probe` every 2 s for up to 90 s (display-class devices
first, so the audio follows the GPU).

## Evidence
Retest: everything back on the first try, codec check OK, GPU control daemon restarted.

## Caveats
The Incus log line keeps appearing; it is harmless when the watcher succeeds.

## Open

## Confirmations
