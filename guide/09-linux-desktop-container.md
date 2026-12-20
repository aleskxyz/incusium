# 09 Linux desktop container

## Goal
A full Linux desktop (here Fedora + KDE Plasma) in a privileged container, on the display GPU and the host's
VTs, started with `incus start`. Everything is set up over SSH from the host; only the final login
happens on the monitor.

## Applies when / skip when
- Optional. Skip if the host itself is the Linux desktop (then the host's display manager must be
  stopped before the VM takes the GPU, with `starting`/`stopped` hooks of the watcher, step 07).

## Decision: which distribution
Any distribution with a current Plasma works. We use **Fedora** ([EXP-0041](../experiences/EXP-0041-fedora-lean-kde-plasma-package-set.md)): it ships the latest Plasma, compatible
with the latest KRDP. We started with Debian 13 ([EXP-0042](../experiences/EXP-0042-debian-lean-kde-plasma-package-set.md)), but its older KRDP had many bugs. If the operator
wants remote desktop into the container ([EXP-0048](../experiences/EXP-0048-krdp-remote-desktop-into-container-session.md)), prefer a distribution with a current Plasma.

## Inputs
| Variable | How to find it |
|---|---|
| Display GPU nodes | `ls -l /dev/dri/by-path/` → `pci-<gpu>-card`, `-render` |
| Host GIDs | `getent group video render input` (must match the container's, or set `gid=`) |

## Steps
1. **Create** a privileged container with nesting (Docker/Flatpak inside), no autostart, `/home` on its own
   volume, and **don't start it yet**:
   ```sh
   incus storage volume create <pool> <ct>-home size=<size>
   incus init images:fedora/<ver> <ct> -c security.privileged=true -c security.nesting=true \
     -c boot.autostart=false -d root,size=<size>                # Debian: images:debian/13
   incus config device add <ct> home disk pool=<pool> source=<ct>-home path=/home
   incus config show <ct> --expanded | grep -B1 -A4 'type: nic'   # the container uses the host network:
   incus config device add <ct> eth0 none                       # only if a profile gives it a NIC (name it like that NIC)
   ```
2. **Container config** (while stopped): [desktop-container-raw.lxc](../reference/container/desktop-container-raw.lxc)
   as `raw.lxc`: host network (Bluetooth needs it), AppArmor unconfined, capability drops
   ([EXP-0045](../experiences/EXP-0045-fedora-container-rpm-cap-set-file-failed.md)), input, sound, `sys:rw`
   (the container's udev must see input devices), disks. The bind of the host's `/` at `/host` is optional and
   commented out in the file; with it, install
   [ct-host-readonly.service](../reference/container/ct-host-readonly.service) in the container
   (`/etc/systemd/system/`, `systemctl enable`), else Plasma breaks
   ([EXP-0046](../experiences/EXP-0046-host-root-bind-breaks-plasma-apparmor.md)).
   `/dev/uhid`, `/dev/rfkill`, `/dev/loop-control` as `unix-char` devices with `required=false`:
   ```sh
   incus config set <ct> raw.lxc="$(cat desktop-container-raw.lxc)" </dev/null   # "raw.lxc=" in one argument: the file contains "=" signs
   for d in uhid rfkill loop-control; do incus config device add <ct> $d unix-char path=/dev/$d required=false; done
   ```
3. **Mask host-touching services before the first start**
   ([EXP-0043](../experiences/EXP-0043-shared-host-network-mask-host-touching-services.md)): mask the network,
   name-resolution, time, firewall, service-announcement, disk-monitor and port-22 units (and their sockets) listed
   there, by pushing symlinks to `/dev/null` into the stopped container:
   ```sh
   ln -sf /dev/null /tmp/null-link
   for u in <units from EXP-0043>; do incus file push -P /tmp/null-link <ct>/etc/systemd/system/$u; done
   incus file push -p ct-nm-90-vpn-only.conf <ct>/etc/NetworkManager/conf.d/90-vpn-only.conf   # before NetworkManager is installed
   ```
   Save the host's `ip -br addr`, `ip route`, `sudo nft list ruleset | md5sum` and `/etc/resolv.conf`, start the
   container (it has only the `default` profile now, so no display devices: `incus start <ct>`) and compare them.
   **DNS**: the image's `/etc/resolv.conf` is a link into the masked `systemd-resolved`, so names don't resolve
   (and `dnf`/`apt` fail). Replace it with a plain file, e.g. the host's (update it if the host's DNS changes):
   `incus exec <ct> -- rm /etc/resolv.conf; incus file push /etc/resolv.conf <ct>/etc/resolv.conf`.
4. **GIDs**: the container's `video`, `render`, `input` must have the host's GIDs
   (`getent group video render input` on both). Fedora's differ: `groupmod -g <host-gid> <group>`, moving any
   group that already has that GID first. Or set `gid=` on the devices.
5. **VTs and login screen**:
   - host: [logind-10-desktop-container.conf](../reference/host/logind-10-desktop-container.conf) →
     `/etc/systemd/logind.conf.d/` (`NAutoVTs=1`), `systemctl restart systemd-logind`; pass `tty0`, `tty2`…`tty5`
     in the desktop profile (step 08);
   - container: [ct-logind-10-container.conf](../reference/container/ct-logind-10-container.conf) →
     `/etc/systemd/logind.conf.d/`, mask `container-getty@1 container-getty@2 getty@tty1` (Fedora also
     `systemd-vconsole-setup`); [ct-sddm-10-kde-container.conf](../reference/container/ct-sddm-10-kde-container.conf) →
     `/etc/sddm.conf.d/` (X11 greeter, Breeze; the Plasma session runs on Wayland).
   Login screen on tty2, the session on tty3.
6. **Desktop packages**: the distribution's KDE collection (Fedora: the `kde-desktop` group; Debian: the
   `kde-plasma-desktop` metapackage), minus what a container desktop doesn't need, in one command; run it with
   `--assumeno` / `-s` first and show the operator the list:
   Fedora [EXP-0041](../experiences/EXP-0041-fedora-lean-kde-plasma-package-set.md),
   Debian [EXP-0042](../experiences/EXP-0042-debian-lean-kde-plasma-package-set.md). Add fonts for the operator's
   languages and the GPU's video decode driver. With NetworkManager managing nothing, fix Discover
   ([EXP-0044](../experiences/EXP-0044-discover-offline-when-networkmanager-manages-nothing.md)).
7. **User and services**:
   ```sh
   useradd -m -s /bin/bash -G wheel,video,render,input,audio <user>    # Debian: sudo instead of wheel
   passwd <user>                                                       # the operator types it (needs a terminal)
   echo LANG=en_US.UTF-8 > /etc/locale.conf                            # or the operator's locale; Debian: update-locale LANG=en_US.UTF-8
   echo 'Port 2222' > /etc/ssh/sshd_config.d/10-port.conf               # sshd on another port than the host's 22
   systemctl enable sddm NetworkManager sshd                           # Debian: ssh instead of sshd
   systemctl add-wants multi-user.target bluetooth.service             # udev doesn't start it in a container
   systemctl set-default graphical.target
   ```
8. **No sleep inside** ([EXP-0047](../experiences/EXP-0047-sleep-in-container-suspends-host.md)):
   [ct-sleep-90-no-sleep.conf](../reference/container/ct-sleep-90-no-sleep.conf) → `/etc/systemd/sleep.conf.d/`
   and mask the sleep targets, so the desktop hides Sleep.
9. **Profiles** (step 08): the display GPU's card and render node and the VTs go into `<ct>-desktop`; another
   GPU's render node, if the host has one, stays on the instance (video decode, headless use). Find the GPU's
   nodes through their stable `by-path` names; the `cardN` numbers can change when the PCI layout or the kernel
   changes, so check them again after such changes. Apply device changes only while stopped:
   ```sh
   card=$(readlink -f /dev/dri/by-path/pci-<gpu>-card); render=$(readlink -f /dev/dri/by-path/pci-<gpu>-render)
   incus profile create <ct>-desktop; incus profile set <ct>-desktop limits.memory=<size>
   incus profile device add <ct>-desktop dri-card unix-char source=$card path=$card
   incus profile device add <ct>-desktop dri-render unix-char source=$render path=$render
   for t in 0 2 3 4 5; do incus profile device add <ct>-desktop tty$t unix-char source=/dev/tty$t path=/dev/tty$t; done
   incus profile create <ct>-headless; incus profile set <ct>-headless limits.memory=<size>
   other=$(readlink -f /dev/dri/by-path/pci-<other-gpu>-render)            # only with another GPU
   incus config device add <ct> dri-render-other unix-char source=$other path=$other
   incus profile add <ct> <ct>-desktop        # or <ct>-headless; switch with incusium (step 08) while stopped
   ```
   Examples: [desktop](../reference/container/profile-fedora-desktop.yaml), [headless](../reference/container/profile-fedora-headless.yaml).
   The games disk device comes in step 10.
10. **Start**: `incus start <ct>`. The login screen appears on the monitor (tty2); the operator logs in there.
    Stop: `incus stop <ct>`. Remote access to the session (optional):
    [EXP-0048](../experiences/EXP-0048-krdp-remote-desktop-into-container-session.md).
11. **Webcam relay** (optional, ask the operator): for a webcam that gives 1080p only as MJPEG, an on-demand
    "HD Webcam" via `v4l2loopback` on the host and a relay service in the container
    ([EXP-0049](../experiences/EXP-0049-webcam-1080p-via-on-demand-v4l2loopback-relay.md)).
12. **Docker** (optional, ask the operator): in its own network namespace, never on the host's network
    ([EXP-0050](../experiences/EXP-0050-docker-in-host-network-container-own-netns.md)); needs the routed bridge of step 02
    for a LAN address. Install `iptables-nft` **before** Docker, so nothing in the container writes
    `iptables-legacy` rules on the host's network.
13. **Brave** (optional, ask the operator): vendor RPM/DEB (not Flatpak), then the cmdline GPU wrapper so
    WebGPU games get an adapter and WebGL 2 still works
    ([EXP-0057](../experiences/EXP-0057-brave-webgpu-linux-arc-angle-gl.md)). Needs Mesa Vulkan + iHD
    (already in the desktop package set, EXP-0041 / EXP-0042). Files:
    [reference/container/brave](../reference/container/brave/). Generate `/etc/brave-gpu.env` from the
    **display** GPU's `by-path` render node (`pci-<gpu>-render`), not `<other-gpu>`. Keep `brave://flags`
    at Default. Verify on a full quit and menu start, not Relaunch from the flags page:
    ```sh
    # inside <ct>, as root, after Brave is installed
    install -m 755 brave-with-gpu /usr/local/libexec/brave-with-gpu
    install -m 644 brave-flags.conf /etc/brave-flags.conf
    # write /etc/brave-gpu.env (commands in EXP-0057)
    mkdir -p /usr/local/share/applications
    sed 's|^Exec=/usr/bin/brave-browser-stable|Exec=/usr/local/libexec/brave-with-gpu|' \
      /usr/share/applications/brave-browser.desktop > /usr/local/share/applications/brave-browser.desktop
    ```
    `brave://gpu`: `Display type: ANGLE_OPENGL`, renderer the display GPU, **WebGPU: Hardware accelerated**,
    Command Line contains `--enable-unsafe-webgpu`, `--flag-switches-begin --flag-switches-end` empty.
    `await navigator.gpu.requestAdapter()` on https is not `null`.

## Verify
```sh
incus exec <ct> -- systemctl is-system-running        # running
incus exec <ct> -- loginctl list-sessions
incus exec <ct> -- sh -c 'ls /dev/dri; eglinfo -B 2>/dev/null | grep -m1 renderer'
incus exec <ct> -- systemctl --failed       # none
incus exec <ct> -- busctl call org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager CanSuspend   # s "no"
ip addr; ip route; sudo nft list ruleset | head     # host: unchanged by the container
```

## Rollback
`incus stop <ct>`; remove the logind drop-in on the host; `incus delete <ct>` removes the container.

## Known experiences
- [EXP-0053](../experiences/EXP-0053-login-screen-dark-when-monitor-appears-later.md): check if the login screen stays black when the monitor was off or switched away (KVM switch) while the container started
- [EXP-0032](../experiences/EXP-0032-tty-stuck-in-graphics-mode-after-container-stop.md): check if the screen is stuck after the container stops
- [EXP-0033](../experiences/EXP-0033-privileged-container-udev-trigger-reaches-host.md): check if host udev/LVM events fire when the container starts
- [EXP-0041](../experiences/EXP-0041-fedora-lean-kde-plasma-package-set.md): check when installing KDE on Fedora
- [EXP-0042](../experiences/EXP-0042-debian-lean-kde-plasma-package-set.md): check when installing KDE on Debian, or if the distribution's Mesa is too old
- [EXP-0043](../experiences/EXP-0043-shared-host-network-mask-host-touching-services.md): check before the first start of a container on the host network
- [EXP-0044](../experiences/EXP-0044-discover-offline-when-networkmanager-manages-nothing.md): check if Discover says there is no internet
- [EXP-0045](../experiences/EXP-0045-fedora-container-rpm-cap-set-file-failed.md): check if dnf fails with `cap_set_file failed`
- [EXP-0046](../experiences/EXP-0046-host-root-bind-breaks-plasma-apparmor.md): check if Plasma doesn't start with the host's / bound into the container
- [EXP-0047](../experiences/EXP-0047-sleep-in-container-suspends-host.md): check if the desktop offers Sleep
- [EXP-0048](../experiences/EXP-0048-krdp-remote-desktop-into-container-session.md): check if you want RDP into the container's session
- [EXP-0049](../experiences/EXP-0049-webcam-1080p-via-on-demand-v4l2loopback-relay.md): check if the webcam gives apps only 640x480
- [EXP-0050](../experiences/EXP-0050-docker-in-host-network-container-own-netns.md): check if Docker should run in the desktop container
- [EXP-0055](../experiences/EXP-0055-coi-from-host-network-container-paths-and-firewall.md): check if a tool in the container (e.g. Coi, step 13) changes the host's firewall or needs host paths
- [EXP-0057](../experiences/EXP-0057-brave-webgpu-linux-arc-angle-gl.md): check if Brave/Chromium should run WebGPU games or WebGL 2 on Intel Arc (especially with a second Intel GPU)
