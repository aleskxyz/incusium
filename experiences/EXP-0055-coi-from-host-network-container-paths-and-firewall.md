---
id: EXP-0055
title: Coi in a container that shares the host's network - the project path must exist on the host, and Coi's firewall rules land on the host
steps: [09, 13]
tags: [coi, ai-agents, desktop-container, host-network, nftables, iptables-legacy, iptables-nft, symlink, setcap]
environment: {incus: "7.7", host_os: Debian 13, guest_os: Fedora 44 container, coi: v0.20.0}
status: fixed
confidence: observed-once
applies_if: "Coi runs inside a container with lxc.net.0.type = none and talks to the host's Incus"
author: original-setup
date: 2026-12-18
contradicts: []
superseded_by: []
---

## Symptom
- Coi passes the current folder's path to Incus (`Mounting workspace <path> -> /workspace`), and Incus
  resolves it on the **host**: a folder that exists only in the container can't be mounted.
- Started from a folder reached through a symlink in the container, Coi passes the symlink's path (`$PWD`), and
  the project refuses it: `Error: launch-container: failed to launch container: cannot protect protected paths:
  /workspace: failed to add disk devices: … Disk source path "<symlink path>/<p>" not allowed`.
- Coi's `sudo nft`/`iptables` rules appear in the host's firewall: tables `ip coi`, `bridge coi`, `netdev coi`,
  and FORWARD accepts for the bridge. With `iptables-legacy` in the container these go into legacy tables
  next to Incus's nftables.
- Without the capability: `Warning: Cannot set immutable attribute on protected paths: ioctl set flags on …: operation not permitted`.

## Cause
- Incus disk devices take host paths.
- The container shares the host's network namespace (EXP-0043): `sudo nft`/`iptables` in it act on the host.
  Coi keeps its tables after a run. Fedora installs `iptables-legacy` with Docker unless `iptables-nft` is
  installed first (EXP-0050).
- Coi sets the immutable flag only with `cap_linux_immutable`; the privileged container's bounding set has it.

## Fix / workaround
- Paths: one neutral path, the same on both sides, without a user name: `/home/coi-projects`. In the
  container it is the mount point of a custom volume `coi-projects`, owned by the user. On the host it is a
  **symlink** to the volume's mount (`/var/lib/incus/storage-pools/<pool>/custom/default_coi-projects` on LVM).
  Incus follows it, and the project's `restricted.devices.disk.paths=/home/coi-projects` accepts it.
  Start Coi from that real path (`cd /home/coi-projects/<p>`), not through a symlink.
- Firewall: `iptables-nft` in the container before Docker (step 09 item 12). Remove Coi's tables when Coi
  is uninstalled (step 13 Rollback).
- Immutable protection: `sudo setcap cap_linux_immutable=ep /usr/local/libexec/coi` (step 13 item 5).

## Evidence
2026-12-18, setup of step 13: `coi run` from `/home/coi-projects/demo` worked (UID 1000, files owned by
1000, GitHub 200, LAN blocked), Coi logged `Host-side immutable protection applied: 5`, its FORWARD rules
were in nftables (`table ip filter`), and after the run no sandbox and no immutable flags were left.
The same folder reached through a symlink in the container was refused with the error above.

## Caveats
- The symlink works only while the container runs; `/var/lib/incus` is root-only, so the host user can't
  read through it (Incus can).
- Projects must be under `/home/coi-projects`; other folders in the container aren't on the host at that path.

## Open

## Confirmations
