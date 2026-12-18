---
id: EXP-0050
title: Docker inside a container that shares the host network - run dockerd and containerd in their own network namespace with nsenter
steps: [01, 09]
tags: [docker, moby, containerd, netns, nsenter, iptables, nftables, desktop-container, host-network, fedora]
environment: {host_os: Debian 13, guest_os: Fedora 44 container, docker: "moby-engine 29.10, containerd 2.4"}
status: fixed
confidence: reproduced
applies_if: "Docker is wanted inside a desktop container that uses the host's network namespace (lxc.net.0.type = none)"
author: original-setup
date: 2026-12-12
contradicts: []
superseded_by: []
---

## Symptom
Risk, avoided: a plain Docker install in a container on the host network puts its bridges, NAT and iptables rules
(FORWARD policy DROP) on the **host**, which breaks the routed guests on the host's bridges and clashes with the
host's firewall. Tried on the way: `NetworkNamespacePath=` in the units made containers fail with
`exec: "sh": executable file not found`.

## Cause
The container shares the host's network namespace (EXP-0043). `NetworkNamespacePath=` also gives the service a
private mount namespace: Docker 29 mounts the container rootfs in dockerd's view, and runc (via containerd) saw an
empty directory.

## Fix / workaround
Docker gets its own network namespace but keeps the container's filesystem (`docker` and `-v ~/project:/app` work as usual):

```
container filesystem ── containerd + dockerd ── netns "docker": eth0 <docker-ip>, docker0 172.17.0.1/16
                                                    │ veth
host network ── <pubbr> ── <veth>   (routed + proxy ARP, step 02)
```

- **Host**: the container can't load modules: [modules-load-docker-ct.conf](../reference/host/modules-load-docker-ct.conf)
  → `/etc/modules-load.d/` (`overlay` and Docker's NAT modules), `modprobe` them once.
- **Container**, files in [reference/container/docker](../reference/container/docker/):
  1. mask `docker.service docker.socket containerd.service` **before** installing, so nothing starts in the host network;
     mask `nftables.service` (it would flush the host's ruleset);
  2. `dnf --setopt=install_weak_deps=False install iptables-nft`, **then**
     `dnf --setopt=install_weak_deps=False install moby-engine docker-cli docker-compose docker-buildx`.
     Both `iptables-nft` and `iptables-legacy` provide `iptables`; without the first, dnf picks `iptables-legacy`, and
     everything in the container that calls `iptables` on the host's network (e.g. Coi, step 13) writes into
     legacy tables next to Incus's nftables. Check: `iptables -V` shows `(nf_tables)`;
  3. [docker-netns](../reference/container/docker/docker-netns) → `/usr/local/sbin/` (fill in `<veth>`, `<pubbr>`, an address from the
     routed range, the LAN gateway), [docker-netns.service](../reference/container/docker/docker-netns.service) → `/etc/systemd/system/`;
  4. drop-ins [docker-service-10-netns.conf](../reference/container/docker/docker-service-10-netns.conf) and
     [containerd-service-10-netns.conf](../reference/container/docker/containerd-service-10-netns.conf): `BindsTo=`/`After=docker-netns.service`,
     `ExecStart=/usr/bin/nsenter --net=/run/netns/docker <the package's own command>` (containerd too: `--network host`
     containers inherit containerd's network);
  5. unmask, `systemctl daemon-reload`, `systemctl enable containerd docker`; `usermod -aG docker <user>` (next login).

Published ports are on `<docker-ip>`, not `localhost`; LAN devices reach it through the host's proxy ARP.

## Evidence
`ip netns list` → docker; `ip -n docker -br addr` → eth0 and docker0; dockerd and containerd have a different
`/proc/<pid>/ns/net` than PID 1; `docker run --rm --network host alpine ip -4 -o addr` shows only the namespace's eth0;
`docker run -d -p 8080:80 nginx:alpine` answered from the container, the host and the LAN. Host routes, iptables, nftables and
`bridge-nf-call-iptables` unchanged; only the veth added to the bridge.

## Caveats
- Socket activation works (`docker.socket` → `docker.service` → netns); stopping Docker removes the namespace and the veth.
- The `docker` group is root-equivalent in a privileged container.
- Images go to the container's rootfs: watch `docker system df`; give `/var/lib/docker` its own volume if needed.
- Loading `iptable_nat` gives the host an empty `nat` table (ACCEPT policies).
- `br_netfilter` isn't needed: with it absent (`/proc/sys/net/bridge` missing, a module on this kernel), outgoing
  traffic, published ports and traffic between containers all work. What it would add is firewall filtering of
  traffic *inside* one Docker network (only relevant with `--icc=false`); traffic between Docker networks is
  routed and still filtered.
- Harmless warnings in Docker's log: `ip6tables ... Module ip6_tables not found` (IPv6 firewall; Docker's IPv6 is
  off), `Failed to read stp_state file "/sys/class/net/docker0/..."` (the container's `/sys` shows the host's network
  namespace, not Docker's), fsverity and SELinux not available.
- Needs the routed bridge of step 02; without LAN addresses, use any host bridge and an address/gateway from its subnet.

## Open

## Confirmations
- 2026-12-17, original-setup: retested on Debian 13 host, kernel 7.3-zabbly (no `br_netfilter` loaded), Docker 29.10.1, container headless: image pulls, container to internet, published port 8080 from the container, the host and another container, container to container on the default bridge (by IP) and on a user network (by name): all OK.
- 2026-12-18, original-setup: with `iptables-nft`: Docker 29.10.1, `iptables -V` → `nf_tables`, Docker's tables (`ip nat`, `ip filter`) only in the `docker` namespace, an `alpine` container reached the internet, the host's nftables unchanged.
