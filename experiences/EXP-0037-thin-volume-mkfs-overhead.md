---
id: EXP-0037
title: Thin volumes cost ~2 % of their size up front once formatted (ext4 journal and inode tables)
steps: [02]
tags: [incus, lvm-thin, ext4, storage, over-provisioning]
environment: {incus: 7.7}
status: info
confidence: observed-once
applies_if: "you create large filesystem volumes on a thin pool"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
A new 150 GiB filesystem volume with ~100 MB of files used ~3.4 GB of the pool.

## Cause
`mkfs.ext4` writes journal and inode tables at creation (~2.2 % of the size).

## Fix / workaround
Size volumes for what they need; grow live later (`incus storage volume set <pool> <vol> size=…`).
Watch over-provisioning: thin volume sizes can exceed the pool; at 100 % data the pool stops writes.

## Evidence

## Caveats

## Open

## Confirmations
