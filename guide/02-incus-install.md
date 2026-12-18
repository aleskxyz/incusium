# 02 Incus install, storage and networks

## Goal
Incus with a storage pool that supports block volumes and snapshots, and networks for the guests.

## Applies when / skip when
- Skip the install if Incus is already there; still check the pool and network sections.

## Inputs
| Variable | How to find it |
|---|---|
| Free disk space / VG | `sudo vgs`, `lsblk` |
| LAN interface | `ip -br link`, `ip route` (Wi-Fi can't be bridged; see below) |

## Steps
1. **Install** Incus from your distribution or the Zabbly repository (Debian/Ubuntu: newer
   Incus and QEMU). Add the operator to `incus-admin`. Install `thin-provisioning-tools` if you use
   LVM thin (needed for checks and repair, [EXP-0030](../experiences/EXP-0030-lvm-thin-pool-check-failed-after-unclean-stop.md)).
2. **Storage pool.** LVM thin, ZFS or btrfs all work. LVM thin example on an existing VG:
   ```sh
   sudo lvcreate --type thin-pool -L <size> --poolmetadatasize 2G -n <thinpool> <vg>
   sudo incus admin init      # or a preseed: storage driver lvm, lvm.vg_name=<vg>, lvm.thinpool_name=<thinpool>
   ```
   Thin pools can be over-provisioned; at 100 % data they stop writes. Leave free space in the
   VG for metadata repair, and watch `sudo lvs` data %.
3. **Images volume** (optional): keep downloaded images off a small root FS:
   `incus storage volume create <pool> images size=30GiB; incus config set storage.images_volume=<pool>/images`.
4. **Networks.**
   - *Private NAT network* (simplest): `incus network create <br> ipv4.address=10.x.y.1/24 ipv4.nat=true ipv4.dhcp=true ipv6.address=none`.
   - *LAN addresses, wired host*: a bridge `<pubbr>` with the wired NIC as its port; guests get addresses
     from the LAN router's DHCP or static ones.
   - *LAN addresses, Wi-Fi host*: a Wi-Fi client can't carry other MAC addresses, so the
     guests can't be bridged onto the LAN. Route a part of the LAN to a host bridge and let the
     host answer ARP for it (proxy ARP)
     ([EXP-0040](../experiences/EXP-0040-wifi-host-lan-addresses-via-proxy-arp.md)):
     1. Pick a guest range `<guest-range>` inside the LAN subnet (e.g. the upper /25 of a /24) and **take it
        out of the LAN router's DHCP pool** (the operator does this on the router). Give the host itself a
        static address outside the range.
     2. Debian/ifupdown: `sudo apt install bridge-utils`, back up `/etc/network/interfaces`, append
        [interfaces-wifi-proxyarp.snippet](../reference/host/interfaces-wifi-proxyarp.snippet) with
        `<wlan>`, `<pubbr>`, `<guest-range>` filled in, then `sudo ifup <pubbr>` (doesn't touch the Wi-Fi
        link; never `ifreload -a` on a Wi-Fi host over SSH). Other network managers: the same
        settings (`proxy_arp=1` on the Wi-Fi interface and the bridge, `ip_forward=1`, the route).
     3. Turn off ICMP redirects ([sysctl-90-no-redirects.conf](../reference/host/sysctl-90-no-redirects.conf),
        `<wlan>` filled in), so nobody is told to bypass the host.
     4. Inside each guest a **static** address from the range, mask of the LAN (e.g. /24), gateway and
        DNS = the LAN router `<lan-router>` (there is no DHCP on `<pubbr>`).
     5. Limits: IPv4 only; no broadcast or mDNS between guests and the LAN.
     Work over SSH with a fallback: change the network from a detached job
     (`systemd-run --unit=<name> <script>`) that restores the old config if the router stops answering.
   - Containers can also share the host network (`lxc.net.0.type = none` in `raw.lxc`).
5. **Profiles for networks.** Keep NICs in small profiles and add them per instance:
   ```sh
   incus profile create private </dev/null; incus profile device add private eth0 nic network=<br>
   incus profile create public </dev/null;  incus profile device add public eth0 nic nictype=bridged parent=<pubbr>
   ```
   Both name the NIC `eth0`: an instance on both networks gets `public` plus a second NIC on the instance
   (`incus config device add <name> eth1 nic network=<br>`). If `incus admin init` put a NIC into the `default`
   profile, remove it there (`incus profile device remove default eth0`) so instances get only the NICs you add.
6. **Private network served by an OpenWrt VM** (optional, **ask the operator**; instead of Incus's DHCP/DNS/NAT
   on `<br>`): firewall rules, DNS names, static leases, port forwards and VPNs are then managed in OpenWrt
   (LuCI/UCI). Cost: the private guests have no network while the router VM is down, and the host itself has no
   address on that network (reach guests with `incus exec`/`incus console`, or through OpenWrt).
   1. OpenWrt VM `<router>` from the Incus image, with no NIC while it is configured, root password set,
      `boot.autostart=true` ([EXP-0051](../experiences/EXP-0051-openwrt-vm-from-incus-image-ships-agent.md)).
   2. In OpenWrt (`incus exec <router> -- sh`), before connecting it; the WAN side on `<pubbr>` with a free
      address `<wan-ip>` from the guest range:
      ```sh
      uci delete network.wan6
      uci set network.wan.proto=static; uci set network.wan.ipaddr=<wan-ip>; uci set network.wan.netmask=<mask>
      uci set network.wan.gateway=<lan-router>; uci add_list network.wan.dns=<lan-router>
      uci set network.lan=interface; uci set network.lan.device=eth1; uci set network.lan.proto=static
      uci set network.lan.ipaddr=<10.x.y.1>; uci set network.lan.netmask=255.255.255.0
      uci set dhcp.lan.dhcpv6=disabled; uci set dhcp.lan.ra=disabled
      uci del_list firewall.@zone[1].network=wan6
      uci commit
      printf 'net.ipv4.conf.all.send_redirects=0\nnet.ipv4.conf.default.send_redirects=0\nnet.ipv6.conf.all.disable_ipv6=1\nnet.ipv6.conf.default.disable_ipv6=1\n' > /etc/sysctl.d/90-router.conf
      ```
      WAN by DHCP instead (e.g. a wired LAN with DHCP, or an Incus NAT network as upstream): keep the image's
      `network.wan.proto=dhcp` and skip the three `wan` lines; connect `eth0` to that network instead of `public`.
      The image's firewall already forwards `lan`→`wan` with NAT and blocks input from `wan`.
   3. The bridge without Incus services. New: `incus network create <br> ipv4.address=none ipv6.address=none </dev/null`.
      An existing Incus network: `incus network set <br> ipv4.address=none ipv6.address=none` **now, before
      connecting the router** (the router takes over `<10.x.y.1>` and DHCP; two would collide). Its guests lose
      the network until the router is up; they renew their lease afterwards (or restart them).
   4. Connect and start: `incus stop <router>; incus profile add <router> public; incus config device add <router> eth1 nic network=<br>; incus start <router>`.
   5. Guests: the `private` profile; they get address, gateway and DNS from OpenWrt.
   Verify from a test guest: a lease in OpenWrt's `/tmp/dhcp.leases`, default route via `<10.x.y.1>`,
   `getent hosts <router>.lan`, a download from the internet.
7. **Web UI** (optional, **ask the operator**; useful for the remote VGA console of step 03 and for the
   operator's own overview). The Zabbly repository packages Canonical's UI for Incus:
   ```sh
   sudo apt-get install incus-ui-canonical
   incus config set core.https_address=<host-ip>:8443 </dev/null   # the host's LAN address only, not a guest bridge
   sudo systemctl restart incus                                      # loads the UI; running instances keep running
   incus config trust add <ui-client-name> </dev/null                # prints a one-time token
   ```
   The operator opens `https://<host-ip>:8443/` on their own machine, accepts the self-signed certificate once,
   lets the UI create a browser certificate and pastes the token (or downloads the `.crt`, and you trust it with
   `incus config trust add-certificate <file> --name <ui-client-name>`; then they import the `.pfx` into the
   browser). A trusted certificate is full admin of Incus, i.e. root on the host: one per person/browser, remove
   with `incus config trust list` / `incus config trust remove <fingerprint>`. Never expose 8443 beyond the LAN.

## Verify
```sh
incus info | grep -E 'server_version|driver'
incus storage info <pool>; sudo lvs <vg> 2>/dev/null || zpool list
incus launch images:debian/13 t1 --profile default --profile <net-profile> && incus exec t1 -- ping -c1 1.1.1.1; incus delete -f t1
ip route | grep <pubbr>; sysctl net.ipv4.conf.<wlan>.proxy_arp net.ipv4.conf.<pubbr>.proxy_arp   # Wi-Fi proxy ARP: route present, both 1
# from another LAN machine: ping a guest on <pubbr> by its address
curl -sk -o /dev/null -w '%{http_code}\n' https://<host-ip>:8443/ui/      # web UI (optional): 200
```

## Rollback
`incus storage delete`, `incus network delete`, remove the package. Web UI: `incus config unset core.https_address`,
`sudo apt-get remove incus-ui-canonical`. OpenWrt option: `incus delete -f <router>`,
then give `<br>` its Incus services back (`incus network set <br> ipv4.address=<10.x.y.1>/24 ipv4.nat=true ipv4.dhcp=true`).

## Known experiences
- [EXP-0037](../experiences/EXP-0037-thin-volume-mkfs-overhead.md): check if you create large filesystem volumes on a thin pool
- [EXP-0030](../experiences/EXP-0030-lvm-thin-pool-check-failed-after-unclean-stop.md): check if Incus won't start after a hard reset ("Check of pool … failed")
- [EXP-0040](../experiences/EXP-0040-wifi-host-lan-addresses-via-proxy-arp.md): check if the host is on Wi-Fi and guests need LAN addresses
- [EXP-0051](../experiences/EXP-0051-openwrt-vm-from-incus-image-ships-agent.md): check if an OpenWrt VM is wanted (router of the private network, firewall) and should have the Incus agent
- [EXP-0052](../experiences/EXP-0052-incus-create-commands-read-stdin-hang-in-agent-shells.md): check if an `incus ... create` command hangs without any operation on the server
