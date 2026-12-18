---
id: EXP-0034
title: With boot.autostart unset, Incus restarts a VM at boot if it was running at shutdown (grabbing the GPU)
steps: [03, 04]
tags: [incus, autostart, boot, gpu]
environment: {incus: 7.7}
status: fixed
confidence: observed-once
applies_if: "a GPU VM without boot.autostart=false"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
Risk: after a host reboot the VM comes back by itself and takes the GPU before the host desktop.

## Cause
Unset `boot.autostart` means "restore the last state".

## Fix / workaround
`incus config set <vm> boot.autostart=false` for the GPU VM; start it by hand.

## Evidence

## Caveats

## Open

## Confirmations
