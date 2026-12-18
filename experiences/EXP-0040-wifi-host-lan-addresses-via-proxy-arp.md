---
id: EXP-0040
title: Guests of a Wi-Fi host get LAN addresses through a routed bridge with proxy ARP
steps: [02]
tags: [network, wifi, proxy-arp, bridge, ifupdown, debian, icmp-redirects]
environment: {host_os: Debian 13, kernel: 7.3-zabbly, incus: 7.7}
status: fixed
confidence: reproduced
applies_if: "the host reaches the LAN only over Wi-Fi (ip route default via a wl* interface) and guests need addresses on the LAN"
author: original-setup
date: 2026-12-13
contradicts: []
superseded_by: []
---

## Symptom
A bridge with the Wi-Fi interface as port doesn't work: guests on it get no LAN traffic, because a
Wi-Fi client can't send or receive frames for other MAC addresses.

## Cause
802.11 client mode carries only the station's own MAC address.

## Fix / workaround
The method:
- a bridge with no ports; the host routes a part of the LAN subnet (the upper /25) to it and
  answers ARP for those addresses on Wi-Fi (`proxy_arp=1` on the Wi-Fi interface and the bridge,
  `ip_forward=1`): [interfaces-wifi-proxyarp.snippet](../reference/host/interfaces-wifi-proxyarp.snippet);
- the range is taken out of the router's DHCP pool; guests use static addresses, the LAN router as
  gateway and DNS;
- ICMP redirects off ([sysctl-90-no-redirects.conf](../reference/host/sysctl-90-no-redirects.conf), and
  `send_redirects=0` on the bridge), so neither the guests nor the LAN hosts are told to bypass the host.

Debian specifics found on the way:
- `iface <bridge> inet static` without an `address` fails with Debian's ifupdown; `inet manual` works and still runs the `post-up` lines.
- `ifreload -a` fails on a Wi-Fi interface; use `ifup <bridge>` (the Wi-Fi link stays up), or reboot.
- At boot `systemd-sysctl` can't set the Wi-Fi interface's `send_redirects` (the driver creates it
  later): harmless, it is set again when the interface appears, and `default=0` covers it.

## Evidence
Tested from a guest at an address in the range: LAN router, host, internet and DNS reachable; a LAN
PC reached the guest. In the guest's ARP table every LAN address has the bridge's MAC (expected with
proxy ARP). After a reboot all `send_redirects` were 0 except `lo`.

## Caveats
IPv4 only. No broadcast or mDNS between guests and the LAN. A router VM inside the range that is a
gateway for LAN devices needs ICMP redirects off as well.

## Open

## Confirmations
