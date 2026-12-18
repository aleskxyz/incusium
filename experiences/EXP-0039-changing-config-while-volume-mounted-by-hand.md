---
id: EXP-0039
title: Don't change an instance's config while you have its volume mounted by hand
steps: [12]
tags: [incus, storage, backup.yaml, lvm]
environment: {incus: 7.7}
status: info
confidence: observed-once
applies_if: "you mount an Incus volume on the host (e.g. to copy data in or repair it) and run incus config commands meanwhile"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
Incus failed to deactivate the LV after a config change made while the volume was mounted by hand on the host.

## Cause
Incus rewrites `backup.yaml` inside the volume on config changes.

## Fix / workaround
Unmount and deactivate first; the config change itself was saved and `backup.yaml` is refreshed
at the next start.

## Evidence

## Caveats

## Open

## Confirmations
