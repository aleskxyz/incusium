---
id: EXP-0031
title: A container's memory cap only protects the VM if it is below the RAM the VM leaves free
steps: [08]
tags: [incus, memory, oom, limits.memory, container, vm]
environment: {incus: 7.7, host_ram: 62 GiB}
status: info
confidence: observed-once
applies_if: "a VM and a container run at the same time"
author: original-setup
date: 2026-12-15
contradicts: []
superseded_by: []
---

## Symptom
Planning question: what happens when the container uses too much RAM while the VM runs?

## Cause
Without a cap, the host's global OOM killer picks the biggest process, which is the VM's QEMU.
A VM's `limits.memory` is allocated as the VM uses it; a container's cap only kills inside the
container if the cap is below what the host actually has free.

## Fix / workaround
Size profiles so that VM + container caps + host (~2–4 GiB) + other instances ≤ host RAM, e.g. on
62 GiB with a 1 GiB router VM: VM 32 GiB, headless container 24 GiB; the desktop container (only
runs without the desktop VM) 60 GiB.

## Evidence

## Caveats

## Open

## Confirmations
