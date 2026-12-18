---
id: EXP-0051
title: OpenWrt VM - the Incus image (images:openwrt) ships the agent; the openwrt.org image doesn't
steps: [02]
tags: [openwrt, router, vm, incus-agent, procd, 9p, vsock, secureboot, sysupgrade]
environment: {host_os: Debian 13, incus: "7.7", guest_os: "OpenWrt 25.12.6 (images:openwrt/25.12, VM)"}
status: info
confidence: reproduced
applies_if: "an OpenWrt instance is wanted (router, firewall) and should be managed with incus exec"
author: original-setup
date: 2026-12-18
contradicts: []
superseded_by: []
---

## Symptom
Incus's Linux agent installer (`install.sh` on the agent's `config` share) stops with
`This script only works on systemd systems`: OpenWrt uses procd. An OpenWrt VM built from the
openwrt.org disk image has no agent, so `incus exec` says `VM agent isn't currently running`.

## Cause
The openwrt.org images contain nothing for Incus. The images on Incus's image server
(`images:openwrt/<ver>`, built by the Incus project) add a procd service `/etc/init.d/incus-agent`, the
helpers `/usr/local/sbin/incus-agent-setup` and `incus-agent-wrapper`, and the 9p and vsock kernel
modules. At every boot the setup copies the agent binary from the host's `config` share, so it always
matches the host's Incus.

## Fix / workaround
Use the Incus image, created **without a NIC**, configured, then connected:
```sh
incus profile show default                # must have no NIC (step 02 item 5 removes it)
incus init images:openwrt/<ver> <router> --vm -c security.secureboot=false -c limits.cpu=1 \
  -c limits.memory=256MiB -c boot.autostart=true </dev/null
incus start <router>                      # no NIC yet; the agent answers after ~25 s
printf '%s\n%s\n' "$PW" "$PW" | incus exec <router> -- passwd    # root has no password by default (LuCI, SSH)
incus exec <router> -- sh                 # configure with uci (network, firewall, dhcp): step 02 item 6
incus stop <router>; incus profile add <router> public; incus config device add <router> eth1 nic network=<br>
incus start <router>
```
- `security.secureboot=false`: the image isn't signed. 256 MiB is enough for routing, DHCP and DNS
  (measured ~96 MiB in use); give more for extra packages (VPN, ad blocking).
- Image defaults: `wan` = `eth0` with DHCP, `wan6`, **no `lan` interface** (so no DHCP server until one is
  configured), firewall zones `lan`/`wan` with `lan`→`wan` forwarding and NAT on `wan`.
- NICs appear in device-name order: `eth0` (from a profile), `eth1` (added on the instance).

Without the agent (e.g. an imported openwrt.org image): manage it over SSH/LuCI, or rebuild it from the
Incus image and copy the UCI config (`sysupgrade -b` backup) over.

## Evidence
2026-12-18, OpenWrt 25.12.6 VM from `images:openwrt/25.12`: `incus exec` works 25 s after start with
nothing installed; exit codes, `incus file push/pull`, OS/process/memory stats in `incus info` work; after
`incus restart` the agent is back in 26 s. Two configurations tested: a member of both networks
(public static address, private DHCP client, no forwarding) and the router of a private network (step 02).

## Caveats
- A **sysupgrade with an openwrt.org image removes the agent files** (they belong to no package):
  update by rebuilding from a newer Incus image instead (not tested: keeping the files across a sysupgrade).
- Anyone in `incus-admin` on the host gets root in the router through the agent.
- Turn ICMP redirects off in a one-armed or LAN-side router (`net.ipv4.conf.all.send_redirects=0`), as on the
  host (step 02).

## Open

## Confirmations
