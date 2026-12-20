# 00 Overview

## What you end up with

| Piece | Role |
|---|---|
| Host | Linux (tested: Debian 13) with Incus; owns all devices when no instance needs them; managed **only over SSH** from another machine |
| Windows VM (optional) | Incus VM; **desktop profile**: the display GPU and whichever of HDMI audio, USB devices, Bluetooth and games disk you pass, on the monitor; **headless profile**: no passthrough, reachable by console/RDP |
| Linux desktop container (optional) | privileged Incus container; **desktop profile**: the display GPU, VTs, input, games disk; **headless profile**: no display GPU (optionally another GPU's render node) |
| Games disk (optional, needs both) | one block volume (GPT + NTFS): a disk in the VM, `/dev/games` in the container |
| AI agent sandboxes (optional, needs the container) | Coi in the desktop container runs coding agents in throwaway containers of one restricted Incus project |
| Device watcher | returns devices to host drivers after an instance stops, stops/starts host services around passthrough, keeps the games volume available (LVM) |

Rule that everything else follows: **the display GPU and the games disk have one user at a time.**
Allowed combinations are in [08](08-profiles.md).

## Steps

| # | Step | Needed for |
|---|---|---|
| [01](01-host-prerequisites.md) | Host prerequisites: BIOS, kernel, IOMMU, sleep, CPU | everything |
| [02](02-incus-install.md) | Incus install, storage pool, networks | everything |
| [03](03-windows-vm.md) | Windows VM | VM |
| [04](04-gpu-passthrough.md) | GPU passthrough and driver handling | VM on the monitor |
| [05](05-gpu-audio.md) | HDMI/DP audio of the GPU | sound through the monitor |
| [06](06-usb-bluetooth.md) | USB devices and Bluetooth | input, webcam, headset, BT in the VM |
| [07](07-device-watcher.md) | Device watcher | sharing devices between host, VM and container |
| [08](08-profiles.md) | Desktop/headless profiles, RAM, safe start orders | switching |
| [09](09-linux-desktop-container.md) | Linux desktop container | Linux desktop on the same GPU |
| [10](10-shared-games-disk.md) | Shared games disk, Steam/Proton | one game install for both |
| [11](11-windows-cleanup.md) | Windows cleanup and preparation | a lean Windows |
| [12](12-maintenance.md) | Snapshots, restore, pool health, updates | keeping it working |
| [13](13-ai-agent-sandboxes.md) | AI coding agents in sandboxes (Coi) | agents that can't touch the host or the LAN |

Which steps run depends on what the operator wants (see Decision points):

| Wanted | Steps |
|---|---|
| always | 01, 02, 07, 08, 12 |
| Windows VM | 03, 04, 11; 05 and 06 per device |
| Linux desktop container | 09 (webcam, Docker, KRDP, Brave optional inside that step) |
| games disk (needs both) | 10 |
| AI agent sandboxes (needs the container) | 13 |

## How to work: over SSH only

Run the whole guide over SSH from another machine (the operator's workstation). Once the VM or the
desktop container has the display GPU, the monitor, keyboard and mouse belong to it, and when Windows
comes up they are gone from the host. Don't rely on a local console, a second monitor, another GPU or
a spare keyboard for anything in this guide. Check that SSH works (key login, a fixed address) before
step 01, and keep the session's commands safe to lose: long or risky jobs go into
`systemd-run --unit=<name>` so a dropped connection doesn't kill them. Windows is managed through the
Incus agent (`incus exec`) or RDP; its installation uses the VM's virtual display viewed remotely (step 03).

## Variables

Fill these in from the fact sheet and use them wherever the guide shows `<name>`.

| Variable | Meaning | Example (ours) |
|---|---|---|
| `<vm>` | Windows VM name | `win11` |
| `<ct>` | desktop container name | `fedora` |
| `<pool>` | Incus storage pool | `default` (LVM thin) |
| `<vg>` / `<thinpool>` | LVM VG and thin pool (LVM pools only) | `incus` / `IncusThinPool` |
| `<zpool>` / `<dataset>` | ZFS pool and dataset (ZFS pools only) | — |
| `<gpu>` | display GPU: the one the monitor is connected to (see below) | `0000:03:00.0` (`8086:56a6`, Arc A310) |
| `<gpu-audio>` | its HDMI/DP audio function, if any | `0000:04:00.0` (`8086:4f92`) |
| `<other-gpu>` | any other GPU, stays with the host (optional) | `0000:00:02.0` (UHD 630) |
| `<usb:…>` | USB devices to pass | `046d:c548`, `25a7:fa70`, `1d6c:0103`, `4c4a:4155`, `8087:0029` |
| `<user>` | Linux user in the container | — |
| `<games-vol>` | games block volume | `games` |
| `<br>` | private bridge (Incus NAT network, or served by OpenWrt) | `privbr0`, `10.10.10.0/24` |
| `<pubbr>` | bridge that gives guests LAN addresses | `pubbr0` |
| `<wlan>` | host's Wi-Fi interface (Wi-Fi hosts only) | — |
| `<guest-range>` | LAN range routed to `<pubbr>` (Wi-Fi hosts), outside the LAN router's DHCP pool | upper /25 of the LAN /24 |
| `<lan-router>` | the LAN's router (gateway and DNS) | `192.168.1.1` |
| `<host-ip>` | the host's LAN address (web UI, SSH) | `192.168.1.100` |
| `<router>` | OpenWrt VM serving `<br>` (optional, step 02) | — |
| `<coi-br>`, `<coi-net>` | bridge and /24 for Coi's sandboxes (optional, step 13) | `coibr0`, `10.99.0.0/24` |
| `<size>`, `<ver>`, `<name>`, `<n>` | per command: a size, a distribution version, an instance or unit name, a number | — |

Scripts and agents: run `incus` commands with an empty stdin (`</dev/null`); `create`, `init`, `launch`,
`profile create`, `storage volume create` and `snapshot create` read YAML from a stdin that isn't a terminal
and wait forever ([EXP-0052](../experiences/EXP-0052-incus-create-commands-read-stdin-hang-in-agent-shells.md)).

## Fact sheet

Read-only. Run on the host and keep the output; agents attach it to their report.

```sh
uname -r; cat /etc/os-release | head -3; cat /proc/cmdline
grep -m1 'model name' /proc/cpuinfo; grep -cE 'vmx|svm' /proc/cpuinfo
free -g; lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
lspci -nnk | grep -A3 -E 'VGA|3D|Display|Audio'
for c in /sys/class/drm/card*-*; do echo "${c##*/} $(cat $c/status) -> $(basename $(readlink -f $c/device/device 2>/dev/null || readlink -f $c/device))"; done   # which GPU has a connected monitor; run while no VM holds a GPU (a passed GPU has no outputs here)
ls /sys/kernel/iommu_groups | wc -l
for g in /sys/kernel/iommu_groups/*; do echo "group ${g##*/}: $(ls $g/devices | tr '\n' ' ')"; done
lsusb; ls -l /dev/dri/by-path/
incus version 2>/dev/null; incus list 2>/dev/null; incus storage list 2>/dev/null; incus profile list 2>/dev/null
sudo vgs 2>/dev/null; sudo lvs 2>/dev/null                 # LVM
zpool list 2>/dev/null; zfs list -o name,used,avail 2>/dev/null   # ZFS
```

## Decision points

- **What to build. Ask the operator** before step 01; each part is optional:
  - the Windows VM (without it: skip 03–06 and 11, and the games disk);
  - the Linux desktop container (without it: skip 09 and the games disk);
  - the shared games disk (step 10; only with both);
  - which devices go to the VM (step 05 audio, step 06 USB and Bluetooth);
  - who serves the private network: Incus (DHCP/DNS/NAT, the default) or an OpenWrt VM (step 02);
  - AI agent sandboxes with Coi (step 13; only with the container).

- **Storage backend.** Commands and experiences are written for **LVM thin** (what we used).
  ZFS and btrfs pools work for everything here; where a step is LVM-specific it says so, and
  you must translate it (e.g. `zfs list` for `lvs`, a zvol path for the LV path). ZFS restores only
  the latest snapshot unless `zfs.remove_snapshots=true` is set on the pool.

- **GPU vendor.** The flow is the same; the reset quirks and driver handling differ. Our
  experiences cover Intel Arc (DG2) only. NVIDIA and AMD have their own well-known quirks
  (e.g. reset problems on some AMD generations); search for experiences with your PCI IDs before
  step 04. With **no** matching experience, follow the generic step 04 and treat the second-start
  test as the real test of your hardware.
- **Which GPU.** Integrated or discrete doesn't matter. Use the GPU the monitor is connected to
  (`connected` in the fact sheet's DRM list):
  - one GPU: use it;
  - several GPUs or several monitors: **ask the operator** which GPU (and so which monitor) the VM
    and the desktop container should use; any other GPU stays with the host (e.g. for video decode),
    but the guide never relies on it for a screen or console.
  Passing an integrated GPU has its own requirements (vendor-specific); no experiences cover it yet.
- **Bluetooth.** Passing a combo Wi-Fi/BT card's Bluetooth (USB part) works and leaves Wi-Fi on
  the host; vendor-specific firmware handling may be needed (step 06).

## Known experiences

- [EXP-0029](../experiences/EXP-0029-pkill-f-matches-own-command-line.md): agents using `pkill -f`/`pgrep -f` in wrapped commands
