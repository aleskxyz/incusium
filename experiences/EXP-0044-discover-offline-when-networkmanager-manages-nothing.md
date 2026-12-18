---
id: EXP-0044
title: Discover says "no internet" when the container's NetworkManager manages no interface; use the netlink network monitor
steps: [09]
tags: [discover, packagekit, networkmanager, gio, desktop-container, host-network, kde]
environment: {guest_os: Fedora 44 container, plasma: 6.8.4}
status: fixed
confidence: reproduced
applies_if: "Discover reports no internet / PackageKit logs 'cacheonly option is activated' in a container whose NetworkManager manages no interface"
author: original-setup
date: 2026-12-12
contradicts: []
superseded_by: []
---

## Symptom
Discover says there is no internet. PackageKit runs cache-only: "Cannot download ... cacheonly option is activated";
`NetworkState` is 1 (offline).

## Cause
NetworkManager manages no host interface (EXP-0043), so it reports `disconnected`; PackageKit asks it through GIO.

## Fix / workaround
[ct-packagekit-10-network-monitor.conf](../reference/container/ct-packagekit-10-network-monitor.conf) →
`/etc/systemd/system/packagekit.service.d/10-network-monitor.conf`: `GIO_USE_NETWORK_MONITOR=netlink` (the kernel
routing table: the host's default route counts as online). `packagekitd` clears its environment, so its
`ExecStart` needs `--keep-environment`.

```sh
systemctl daemon-reload; systemctl restart packagekit
busctl get-property org.freedesktop.PackageKit /org/freedesktop/PackageKit org.freedesktop.PackageKit NetworkState   # u 2
```

## Evidence
`NetworkState` u 2 afterwards; Discover lists and installs updates.

## Caveats
With weak dependencies off, Discover also needs its backends installed (EXP-0041).

## Open

## Confirmations
