---
id: EXP-0041
title: A lean but usable KDE Plasma on Fedora 44 in a container - the kde-desktop group without weak deps, minus what a container doesn't need
steps: [09]
tags: [fedora, kde, plasma, dnf, dnf-group, kde-desktop, install_weak_deps, sddm, plasma-login-manager, pipewire, discover, fonts, desktop-container]
environment: {host_os: Debian 13, guest_os: Fedora 44 container, plasma: 6.8.4, mesa: 26.2.8, dnf: 5.4.9}
status: info
confidence: reproduced
applies_if: "a Fedora desktop container should get KDE Plasma"
author: original-setup
date: 2026-12-17
contradicts: []
superseded_by: []
---

## Symptom
The full "KDE Plasma Workspaces" environment (`@kde-desktop-environment`) adds office, PIM, Firefox,
printing, accessibility and more; the `kde-desktop` group alone, with weak dependencies, is 1270
packages (4 GiB). A font installed with weak deps on pulled ~240 more font packages (632 MB).

## Cause
Fedora's groups list "default" packages for a full workstation, and weak dependencies (Recommends)
cascade.

## Fix / workaround
Install the **`kde-desktop` group** as the collection, without weak deps, excluding the packages a
container desktop doesn't need, plus a short list the group doesn't bring:

```sh
dnf -y upgrade
dnf -y install --setopt=install_weak_deps=False \
  --exclude='<exclude list below, comma-separated>' \
  @kde-desktop sddm sddm-breeze sddm-x11 \
  kate breeze-gtk pipewire wireplumber rtkit mesa-vulkan-drivers \
  PackageKit plasma-discover-packagekit plasma-discover-kns \
  openssh-server fuse glibc-langpack-en gstreamer1-plugins-good gstreamer1-plugins-bad-free
echo 'install_weak_deps=False' >> /etc/dnf/dnf.conf      # keep it lean for later installs
```

Excluded from the group, by reason:

| Reason | Packages |
|---|---|
| login: Fedora 44's new `plasma-login-manager` is replaced by SDDM (tested in the container: X11 greeter on a VT) | `plasma-login-manager kcm-plasmalogin kde-settings-plasmalogin plasma-setup` |
| release variant: keep the container's own | `fedora-release-kde-desktop` |
| locales: only English is used (`glibc-langpack-en` instead, 227 MB less) | `glibc-all-langpacks` |
| PIM, online accounts, file indexing | `akonadi-server akonadi-server-mysql kaccounts-providers kio-gdrive signon-kwallet-extension kunifiedpush kf6-baloo-file` |
| apps not wanted | `khelpcenter kfind kde-partitionmanager kde-inotify-survey kwrite plasma-desktop-doc krfb kjournald kdebugsettings audiocd-kio kio-admin` |
| hardware/system services that belong to the host | `firewall-config fprintd-pam thermald systemd-oomd-defaults plasma-thunderbolt plasma-disks colord-kde` |
| printing, sharing, vault | `cups-pk-helper plasma-print-manager samba-usershares kdenetwork-filesharing plasma-vault` |
| Fedora workstation extras | `toolbox fedora-flathub-remote fedora-workstation-repositories NetworkManager-config-connectivity-fedora PackageKit-command-not-found abrt-desktop` |
| VPN plugins (only WireGuard is used) | `plasma-nm-l2tp plasma-nm-openconnect plasma-nm-openswan plasma-nm-openvpn plasma-nm-pptp plasma-nm-vpnc` |
| VLC backends (GStreamer is used) | `phonon-qt6-backend-vlc vlc-plugin-gstreamer` |

As one argument:
`--exclude='plasma-login-manager,kcm-plasmalogin,kde-settings-plasmalogin,plasma-setup,fedora-release-kde-desktop,glibc-all-langpacks,akonadi-server,akonadi-server-mysql,kaccounts-providers,kio-gdrive,signon-kwallet-extension,kunifiedpush,kf6-baloo-file,khelpcenter,kfind,kde-partitionmanager,kde-inotify-survey,kwrite,plasma-desktop-doc,krfb,kjournald,kdebugsettings,audiocd-kio,kio-admin,firewall-config,fprintd-pam,thermald,systemd-oomd-defaults,plasma-thunderbolt,plasma-disks,colord-kde,cups-pk-helper,plasma-print-manager,samba-usershares,kdenetwork-filesharing,plasma-vault,toolbox,fedora-flathub-remote,fedora-workstation-repositories,NetworkManager-config-connectivity-fedora,PackageKit-command-not-found,abrt-desktop,plasma-nm-l2tp,plasma-nm-openconnect,plasma-nm-openswan,plasma-nm-openvpn,plasma-nm-pptp,plasma-nm-vpnc,phonon-qt6-backend-vlc,vlc-plugin-gstreamer'`

The group still brings the useful small tools: Konsole, Dolphin, Ark, Spectacle, KDE Connect, Discover,
System Monitor, KInfoCenter, KWallet Manager, KMenuEdit, Plasma Welcome, KRDP, thumbnailers, Plasma addons.

Added later, also without weak deps:
- fonts for the scripts the operator types, e.g. Persian `default-fonts-fa google-noto-sans-arabic-vf-fonts`
  (without them letters typed with the `fa` layout are invisible); with weak deps on, one CJK font package
  pulled ~240 others;
- hardware video decode (RPM Fusion free + nonfree): `intel-media-driver mesa-va-drivers-freeworld libvpl intel-vpl-gpu-rt`;
- `steam` (RPM Fusion nonfree).

Cleaning an existing install: `dnf leaves` lists packages nothing depends on; remove the ones nobody chose,
e.g. fonts pulled as weak deps and `glibc-all-langpacks` when one locale is enough.

## Evidence
Dry runs in a fresh `images:fedora/44` container (2026-12-17): the command above installs 713 packages
(2 GiB) without errors, none of the excluded ones; the `kde-desktop` group without exclusions: 935 packages
(3 GiB) without weak deps, 1270 (4 GiB) with. The packages it brings cover everything the desktop
container in daily use has (KWin on Wayland with OpenGL ES on the Arc, PipeWire realtime threads,
Bluetooth, Discover, KRDP), plus Ark, thumbnailers, Plasma addons, KCharSelect and Filelight.
A full install with this command in a fresh container built only from step 09 (2026-12-18): 713 packages, exit 0
(one harmless message: `Failed to preset unit: Unit plasma-kded.service does not exist`); after a reboot
`running`, 0 failed units, 924 rpms, `/usr` 2.9 GB, against 1229 rpms and 5.2 GB in the container in daily use
(the difference is its optional extras: fonts, Docker, browser, IDE, Steam, RPM Fusion). No KDE core package of
the daily container is missing.
In the daily container, removing the weak-dep fonts and `glibc-all-langpacks` (dry run) frees 586 MiB and removes nothing else.

## Caveats
- Fedora 44's `kde-desktop` group uses `plasma-login-manager`; this setup keeps SDDM, which is what was
  tested with the container's VTs. `plasma-login-manager` in a container is untested.
- Without `upower` (a weak dep) the journal shows `UPowerManager::allDevices() error: ... "The name is not
  activatable"`; harmless on a desktop without battery.
- The group enables `avahi-daemon`: mask it in a container on the host network (EXP-0043).
- Group contents change between Fedora releases: run the install with `--assumeno` first and read the list.

## Open

## Confirmations
