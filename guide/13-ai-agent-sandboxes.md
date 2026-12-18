# 13 AI coding agents in sandboxes (Coi)

## Goal
Run AI coding agents (Claude Code, Codex, OpenCode, goose and others) in throwaway Incus containers with
[Coi](https://github.com/coipond/coi), started from the Linux desktop container on projects in their own volume.
Coi reaches the host's Incus with its own certificate and works in one restricted Incus project, and limits
each sandbox's network (internet yes, LAN no).

```
desktop container (host network)          host Incus
  coi ── HTTPS, own certificate ────────▶ project "coi" ── sandbox containers on <coi-br>
  /home/coi-projects/<p>  ◀── same path ── /home/coi-projects → symlink to the volume "coi-projects"
```

## Applies when / skip when
- Optional: **ask the operator**. Needs step 02 (web UI item: `core.https_address`) and the desktop
  container of step 09 with `iptables-nft` (its item 12).
- Skip without the desktop container. Coi can also run on the host itself (its own installer); not covered here.

## Inputs
| Variable | How to find it |
|---|---|
| `<user>`, `<uid>` | the container user: `incus exec <ct> -- id <user>` (tested: UID 1000) |
| `<coi-br>`, `<coi-net>` | a new bridge name and an unused /24: `ip -4 route` on the host (ours: `coibr0`, `10.99.0.0/24`) |
| `<size>` | space for all projects together, e.g. `20GiB` (thin: only used blocks count) |
| `<vol-path>` | the volume's mount on the host while `<ct>` runs: `findmnt -rn -o TARGET \| grep custom/default_coi-projects` (LVM: `/var/lib/incus/storage-pools/<pool>/custom/default_coi-projects`) |
| `<host-ip>` | `incus config get core.https_address` |

## Steps
1. **Host: bridge and restricted project** (approval: it creates a network and a project):
   ```sh
   incus network create <coi-br> ipv4.address=<coi-net-first-ip>/24 ipv4.nat=true ipv6.address=none </dev/null
   incus project create coi </dev/null \
     -c features.images=true -c features.profiles=true -c features.storage.volumes=true -c features.networks=false \
     -c restricted=true \
     -c restricted.networks.access=<coi-br> \
     -c restricted.devices.disk=allow -c restricted.devices.disk.paths=/home/coi-projects \
     -c restricted.containers.nesting=allow -c restricted.containers.interception=allow \
     -c restricted.containers.lowlevel=allow \
     -c restricted.idmap.uid=<uid> -c restricted.idmap.gid=<uid>
   incus profile device add default root disk path=/ pool=<pool> --project coi </dev/null
   incus profile device add default eth0 nic network=<coi-br> name=eth0 --project coi </dev/null
   ```
   Each `allow` is something Coi uses ([EXP-0054](../experiences/EXP-0054-coi-restricted-incus-project-needs.md)):
   nesting (Docker in the sandbox), syscall interception, low-level keys (`limits.memory.swap`, `raw.idmap`),
   the UID/GID of the project files. The bridge stays in the `default` project: a bridge inside a project needs OVN.
   Optional caps for all sandboxes together: `incus project set coi limits.memory=<size> limits.instances=<n>`.

   What the project's restrictions give: everything created in `coi` gets only these allowances, whoever
   asks (sandboxes can't mount other host paths or use other networks). What they don't: Coi's certificate
   is a full one (item 3), so Coi could also work in other projects, and `lowlevel=allow` also allows
   `raw.lxc` in this one. They guard against Coi's mistakes inside its project, not against a hostile user
   of the desktop container, who is root-equivalent on the host anyway (privileged container, step 09).
2. **Host: the projects volume, at the same path on both sides.** Coi passes the current folder's path to Incus, and Incus
   reads it on the host ([EXP-0055](../experiences/EXP-0055-coi-from-host-network-container-paths-and-firewall.md)).
   Use one neutral path, the same on both sides and without a user name, so neither side's user names matter:
   `/home/coi-projects`. The projects get their own volume: own size limit and snapshots, apart from the
   container's home and system. In `<ct>` the volume is mounted at that path; on the host the path is a
   symlink to the volume's mount:
   ```sh
   test -e /home/coi-projects && echo "exists: pick another path"   # must print nothing
   incus storage volume create <pool> coi-projects size=<size> </dev/null
   incus config device add <ct> coi-projects disk pool=<pool> source=coi-projects path=/home/coi-projects </dev/null
   incus exec <ct> -- chown <uid>:<uid> /home/coi-projects </dev/null
   sudo ln -s <vol-path> /home/coi-projects
   ```
   The device is on the instance, not on a profile, so it stays through profile switches (step 08).
   The link works only while `<ct>` runs, which is when Coi is used. Projects must be under
   `/home/coi-projects`, and Coi must be started from that real path, not through a symlink to it.
3. **Host: a certificate token** for Coi:
   ```sh
   incus config trust add <ct>-coi --quiet </dev/null   # prints a one-time token
   ```
   A full-access certificate: Coi must read `<coi-br>`'s address to scope its network rules, and a
   certificate restricted to the project can't ([EXP-0056](../experiences/EXP-0056-coi-restricted-certificate-hides-bridge-gateway.md)).
4. **Container: packages and sudo.**
   - `iptables -V` must show `(nf_tables)` (step 09 item 12); `nftables.service` stays masked.
   - The Incus client: Fedora `dnf install incus-client`, Debian `apt-get install incus-client`.
   - Coi runs `sudo nft` and `sudo iptables` for its firewall rules. Tested with the user's passwordless sudo;
     Coi's own installer writes only `<user> ALL=(ALL) NOPASSWD: /usr/sbin/nft` to `/etc/sudoers.d/coi-nft`.
     The container shares the host's network, so these rules land in the **host's** firewall
     ([EXP-0055](../experiences/EXP-0055-coi-from-host-network-container-paths-and-firewall.md)).
5. **Container: install Coi** from its release, checksum checked, with the capability for its immutable
   protection of git hooks and IDE configs:
   ```sh
   v=<ver>   # e.g. v0.20.0 (tested); latest: github.com/coipond/coi/releases
   cd "$(mktemp -d)"
   curl -fsSLO https://github.com/coipond/coi/releases/download/$v/coi-linux-amd64
   curl -fsSLO https://github.com/coipond/coi/releases/download/$v/checksums.txt
   grep coi-linux-amd64 checksums.txt | sha256sum -c -
   sudo install -m 0755 coi-linux-amd64 /usr/local/libexec/coi
   sudo setcap cap_linux_immutable=ep /usr/local/libexec/coi     # again after every update
   ```
   Wrapper [coi-wrapper](../reference/container/coi/coi-wrapper) → `/usr/local/bin/coi` (0755): it gives Coi
   its own Incus client config and certificate, with the project `coi` as its default, separate from the user's own remote.
6. **Container, as `<user>`: Coi's remote and config.**
   ```sh
   export INCUS_CONF=~/.config/incus-coi
   incus remote add host <token> --accept-certificate
   incus remote switch host && incus project switch coi
   ```
   [coi-config.toml](../reference/container/coi/coi-config.toml) → `~/.coi/config.toml` (fill in `<pool>`).
7. **Build and use:**
   ```sh
   coi build                       # ~5 min: Ubuntu image with Docker and the agent tools, in project coi
   cd /home/coi-projects/<p> && coi shell  # interactive agent; coi run -- <cmd> for one command
   ```
   Tool login and options: Coi's README and wiki. Coi creates empty `.claude`, `.codex`, `.husky` and
   `.vscode` folders in a project to mount them read-only.

## Verify
```sh
# container, as <user>
INCUS_CONF=~/.config/incus-coi incus network show <coi-br> | grep ipv4.address   # expected: the bridge's address
coi health        # expected FAIL only: "incus-admin group not found" (no local Incus; harmless)
cd /home/coi-projects/<p> && coi run -- sh -c 'id -u; ls -ln /workspace; curl -s -o /dev/null -w "%{http_code}\n" https://github.com; curl -m 4 http://<lan-router>'
# expected: <uid>, the project files owned by <uid>, 200, then a connection error (LAN blocked)
# host
incus list --project coi    # expected: empty after the run
sudo nft list tables        # expected: Incus's tables plus "ip coi", "bridge coi", "netdev coi" (Coi's, kept)
# during a run: the DNS and DHCP accepts in "ip coi" name the gateway: ip daddr <coi-br address>
```

## Rollback
```sh
# host
for f in $(incus image list --project coi -f csv -c F </dev/null); do incus image delete $f --project coi </dev/null; done
incus profile device remove default eth0 --project coi </dev/null
incus project delete coi </dev/null
incus network delete <coi-br> </dev/null
incus config trust list </dev/null    # then: incus config trust remove <fingerprint of <ct>-coi>
sudo rm /home/coi-projects           # the symlink
incus config device remove <ct> coi-projects </dev/null
incus storage volume delete <pool> coi-projects </dev/null   # deletes the projects: copy them out first
sudo nft delete table ip coi; sudo nft delete table bridge coi; sudo nft delete table netdev coi
# container
sudo rm /usr/local/bin/coi /usr/local/libexec/coi; rm -rf ~/.coi ~/.config/incus-coi
```
Incus may leave empty `bridge incus` and `netdev incus` tables from the sandboxes' NICs; they are harmless.

## Known experiences
- [EXP-0054](../experiences/EXP-0054-coi-restricted-incus-project-needs.md): check if Coi fails with "forbidden", "shift" or bridge errors in a restricted project
- [EXP-0056](../experiences/EXP-0056-coi-restricted-certificate-hides-bridge-gateway.md): check if Coi's network rules or `coi health` miss the bridge's address
- [EXP-0055](../experiences/EXP-0055-coi-from-host-network-container-paths-and-firewall.md): check if Coi runs in a container that shares the host's network
- [EXP-0050](../experiences/EXP-0050-docker-in-host-network-container-own-netns.md): check if the container has `iptables-legacy` (install `iptables-nft`)
- [EXP-0043](../experiences/EXP-0043-shared-host-network-mask-host-touching-services.md): why the desktop container shares the host's network
