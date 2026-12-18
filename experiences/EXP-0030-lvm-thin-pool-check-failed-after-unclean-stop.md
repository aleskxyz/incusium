---
id: EXP-0030
title: "After an unclean host stop, Incus can't start: thin pool check failed (leaked blocks); repair with lvconvert --repair"
steps: [02, 12]
tags: [incus, lvm, lvm-thin, thin_check, thin-pool, repair]
environment: {incus: 7.7, host_os: Debian 13}
status: fixed
confidence: observed-once
applies_if: "incus fails to start with 'Check of pool <vg>/<pool> failed (status:64). Manual repair required!'"
author: original-setup
date: 2026-12-14
contradicts: []
superseded_by: []
---

## Symptom
After a hard reset Incus restarted every ~10 min for hours, all instances down:
`lvchange --activate y ... exit status 5 (Check of pool incus/IncusThinPool failed (status:64). Manual repair required!)`

## Cause
`thin_check` (read-only, on the metadata activated as a component) found only
"8 data blocks have leaked"; the trees were fine.

## Fix / workaround
```
sudo systemctl stop incus.service incus.socket <watcher>
sudo lvconvert -y --repair <vg>/<pool>
sudo lvchange -ay <vg>/<pool>
sudo systemctl start incus.socket incus.service <watcher>
```
Old metadata is kept as `<pool>_meta0`; remove it (`lvremove`) once everything works.
Needs `thin-provisioning-tools` installed beforehand.

## Evidence
Pool rw, no `needs_check`, all volumes listed, instances started.

## Caveats
Free VG space is needed for the repair (spare metadata). Thin pools without autoextend stop
writes at 100 %; watch `lvs` data %.

## Open
Cause of the reset (no log).

## Confirmations
