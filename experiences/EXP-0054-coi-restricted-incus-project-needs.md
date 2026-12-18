---
id: EXP-0054
title: Coi in a restricted Incus project - the project must allow low-level keys, the user's UID/GID and nesting, and Coi must not use shift
steps: [13]
tags: [coi, ai-agents, incus-project, restricted-project, raw.idmap, shift, ovn, desktop-container]
environment: {incus: "7.7 (server), 6.23 (client in the container)", host_os: Debian 13, guest_os: Fedora 44 container, coi: v0.20.0}
status: fixed
confidence: observed-once
applies_if: "Coi's Incus project has restricted=true (incus project get <project> restricted → true)"
author: original-setup
date: 2026-12-18
contradicts: []
superseded_by: []
---

## Symptom
In a project with `restricted=true` and only nesting, interception, disk paths and network access allowed,
`coi build` works, but sandboxes fail with:

```
Error: Failed checking if instance creation allowed: Use of low-level config "limits.memory.swap" on container "coi-…" of project "coi" is forbidden
Error: launch-container: failed to launch container: exit status 1: Error: Failed to start device "workspace": The "shift" property cannot be used with a restricted source path
```

A bridge created inside the project: `Error: OVN is required for projects with "features.networks" enabled`.
`coi health` reports `[FAIL] Permissions : incus-admin group not found`.

## Cause
- Coi sets `limits.memory.swap` (and with `disable_shift`, `raw.idmap`): low-level keys, blocked unless
  `restricted.containers.lowlevel=allow`.
- Incus refuses `shift=true` on a disk device whose source is limited by `restricted.devices.disk.paths`.
  Coi's `disable_shift = true` maps the owner with `raw.idmap` instead, which needs `restricted.idmap.uid/gid`.
- Bridges in a project need OVN, so the bridge stays in `default` and the project uses it.
- The project's restrictions apply to every client working in it, also to one with a full-access certificate.
- `incus-admin` is a local group; with a remote it doesn't matter.

## Fix / workaround
Project and Coi settings in step 13 (items 1 and 6): `restricted.containers.lowlevel=allow`,
`restricted.idmap.uid=<uid>`, `restricted.idmap.gid=<uid>`, plus `nesting` and `interception`; in
`~/.coi/config.toml` `[incus] disable_shift = true` ([coi-config.toml](../reference/container/coi/coi-config.toml)).
Keep the bridge in the `default` project and allow it with `restricted.networks.access`.

## Evidence
2026-12-18, setup of step 13 (full-access certificate, EXP-0056): `coi build` built `coi-default`;
`coi run` in `restricted` mode: UID 1000 inside, the project files owned by 1000, a file written back seen in
the container, `https://github.com` 200, the LAN router and the host's address blocked; no sandbox and no
immutable flags left. A full-access client adding `source=/etc` to the project's profile got
`Disk source path "/etc" not allowed`.

## Caveats
- `lowlevel=allow` also allows `raw.lxc` in that project: the restrictions limit what sandboxes get by
  default, not what a client that wants to reach the host can do.
- Tested with UID 1000 only.
- Coi's certificate must not be restricted to this project: see EXP-0056.

## Open

## Confirmations
