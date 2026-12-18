---
id: EXP-0043
title: A desktop container on the host's network must not run services that manage the host's network, time, disks or port 22
steps: [09]
tags: [desktop-container, host-network, lxc.net.0.type-none, firewalld, networkmanager, systemd-networkd, resolved, sshd, fedora, debian]
environment: {host_os: Debian 13, guest_os: "Fedora 44 / Debian 13 containers"}
status: fixed
confidence: reproduced
applies_if: "the container shares the host network namespace (lxc.net.0.type = none), e.g. for Bluetooth"
author: original-setup
date: 2026-11-23
contradicts: []
superseded_by: []
---

## Symptom
Risk, avoided before the first boot: with the host's network namespace, the container's own services
act on the host: `firewalld` would rewrite the host's nftables, `systemd-networkd`/NetworkManager would
take over the host's interfaces, `systemd-resolved` its DNS, chrony/timesyncd its clock, `sshd.socket` port 22,
LVM/RAID monitors the host's disks.

## Cause
Bluetooth sockets only work in the host's network namespace, so the desktop container shares it
(no NIC of its own). Distribution templates enable network services by default.

## Fix / workaround
Mask before the first boot (offline in the rootfs, or right after creating it, before starting):
- template-enabled: `systemd-networkd.service` and its sockets (`systemd-networkd.socket`, `-varlink.socket`,
  `-resolve-hook.socket`), `systemd-networkd-persistent-storage.service`, `systemd-network-generator`,
  `systemd-resolved.service` and its sockets (`-varlink.socket`, `-monitor.socket`), `fstrim.timer`;
- pulled in by packages later: `firewalld`, `chronyd`, `systemd-timesyncd`, `ModemManager`, `wpa_supplicant`,
  `NetworkManager-wait-online`, `sshd.socket`/`ssh.socket`, `smartd`, `lvm2-monitor`, `mdmonitor`, `multipathd`
  and `multipathd.socket`, `raid-check.timer`, `avahi-daemon.service` and `.socket` (Fedora's `kde-desktop` group
  enables it; on the host network it announces the container's name for the host), `nftables.service` (if
  installed, e.g. by Docker: it would load a ruleset into the host's firewall)
  (Debian: also `networking`, `postfix`);
- kernel filesystems shared with the host: `sys-kernel-config.mount`, `sys-kernel-debug.mount`.

Masking `systemd-resolved` breaks the image's `/etc/resolv.conf` (a link to `/run/systemd/resolve/stub-resolv.conf`):
replace it with a plain file, e.g. a copy of the host's.
Optional, not host-touching: disable `systemd-homed`, `systemd-userdbd.socket` and `dnf-makecache.timer`.

NetworkManager may run only if it manages nothing of the host's, e.g. only the WireGuard links it creates
([ct-nm-90-vpn-only.conf](../reference/container/ct-nm-90-vpn-only.conf), in place **before** NetworkManager is
installed). The container's sshd on another port (e.g. 2222), the host's stays on 22.
`bluetooth.service` isn't started by udev in a container: `systemctl add-wants multi-user.target bluetooth.service`.

## Evidence
After each boot the host's `ip addr`, routes, `nft list ruleset` and `/etc/resolv.conf` were unchanged;
`bluetoothctl show` → Powered: yes.

## Caveats
A full-tunnel WireGuard connection in the container also routes the host's traffic.

## Open

## Confirmations
- 2026-12-18, original-setup: a fresh container built only from step 09 (Fedora 44): with the mask list above, the host's addresses, routes, nftables ruleset, resolv.conf and time sync stayed unchanged across first start, package install and reboot. Before avahi was added to the list, the group's `avahi-daemon` ran on the host network; the broken `resolv.conf` link was found the same way.
