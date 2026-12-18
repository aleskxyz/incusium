---
id: EXP-0056
title: Coi needs a full-access certificate - one restricted to its project can't read the bridge's address, so Coi can't scope its network rules
steps: [13]
tags: [coi, ai-agents, restricted-certificate, incus-project, gateway, nftables, network-isolation]
environment: {incus: "7.7 (server), 6.23 (client in the container)", host_os: Debian 13, guest_os: Fedora 44 container, coi: v0.20.0}
status: workaround
confidence: observed-once
applies_if: "Coi uses an Incus remote whose certificate is restricted (incus config trust show <fp> → restricted: true) and a bridge from the default project"
author: original-setup
date: 2026-12-18
contradicts: []
superseded_by: []
---

## Symptom
With a certificate restricted to Coi's project:
- `incus network show <coi-br>` returns `config: {}` (no `ipv4.address`); `coi health`:
  `[FAIL] Network bridge : <coi-br> has no IPv4 address`.
- `allowlist` mode: `failed to determine gateway IP (required for allowlist mode)`.
- `restricted` mode on v0.20.0 starts, but logs `Warning: Could not auto-detect gateway IP` (not shown by
  `coi run`) and allows DNS (53) and DHCP (67) to every address of the host instead of the gateway only.
  Coi's master branch (commit 45e8124, "fix(network): fail restricted mode when the gateway cannot be
  detected (#1348)", not released yet) refuses to start instead.

## Cause
Coi reads the sandbox's gateway from the bridge's `ipv4.address`. A certificate restricted to a project
sees a `default`-project network without its config, and Coi has no setting for the gateway.

## Fix / workaround
A full-access certificate for Coi (step 13 item 3): `incus config trust add <ct>-coi --quiet`. Coi still
works in its project `coi`, whose restrictions still apply (EXP-0054); the certificate itself is no longer
kept out of other projects.

## Evidence
2026-12-18, setup of step 13: through the full-access certificate `incus network show <coi-br>` shows
`ipv4.address`; during a `restricted` run the host's `ip coi` table accepts DNS and DHCP for the gateway only
(`ip daddr <gateway> … th dport 53 accept`); GitHub 200, the LAN router and the host's address blocked.

## Caveats
- Anything holding Coi's client key can manage every instance on the host. In the desktop container of
  step 09 that adds no exposure: its user is root-equivalent on the host.

## Open
- A fallback in Coi (gateway from the sandbox's default route, or a setting) would allow a restricted
  certificate again.

## Confirmations
