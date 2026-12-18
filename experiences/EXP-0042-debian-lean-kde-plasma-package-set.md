---
id: EXP-0042
title: A lean KDE Plasma on Debian 13 in a container - kde-plasma-desktop with recommends, minus the extras in the same command; Mesa from backports for Arc
steps: [09]
tags: [debian, kde, plasma, apt, metapackage, recommends, backports, mesa, intel-arc, drkonqi, desktop-container]
environment: {host_os: Debian 13, guest_os: Debian 13 container, mesa: "25.0.7 -> 26.1.6 (trixie-backports)"}
status: info
confidence: reproduced
applies_if: "a Debian desktop container should get KDE Plasma; or Debian's Mesa is too old for the GPU"
author: original-setup
date: 2026-12-17
contradicts: []
superseded_by: []
---

## Symptom
`kde-plasma-desktop` is Debian's smallest Plasma metapackage, but with its recommends (cascading) it pulls
1417 packages, including Firefox ESR, KWrite, Konqueror, KFind, KHelpCenter, Partition Manager, browser
integration, all Noto "extra" and CJK-extra fonts (~700 MB), Plasma Vault, a backup tool with git, and speech
recognition data. Without recommends it lacks the basics (sound, network and screen settings, Konsole).

## Cause
Recommends of the metapackages, installed by default and followed recursively.

## Fix / workaround
Install the **metapackage as the collection, with recommends**, and exclude the unwanted ones in the same
command (`package-` tells apt not to install it):

```sh
apt-get update && apt-get -y full-upgrade
apt-get -y install locales            # enable en_US.UTF-8, update-locale LANG=en_US.UTF-8
apt-get -y install kde-plasma-desktop kwin-wayland sddm-theme-breeze kate kde-spectacle pipewire-audio \
  firefox-esr- konqueror- kfind- khelpcenter- partitionmanager- kwrite- \
  webext-plasma-browser-integration- kde-inotify-survey- libpam-fprintd- kwin-x11- \
  fonts-noto-extra- fonts-noto-cjk-extra- fonts-noto-ui-extra- plasma-vault- ibus- \
  pocketsphinx-en-us- kdenetwork-filesharing- kio-gdrive- kaccounts-providers- kup-backup- bup-
echo 'APT::Install-Recommends "false";' > /etc/apt/apt.conf.d/90-no-recommends   # later installs stay lean
```

Brings: SDDM, KWin (Wayland), Konsole, Dolphin, System Settings, Kate, KDE Connect, Discover, System Monitor,
KInfoCenter, Spectacle, KWallet Manager, Plasma Welcome, KMenuEdit, network/sound/Bluetooth/power/screen settings,
portals, GTK theming, PipeWire. `drkonqi` stays (Plasma requires it).

For Intel Arc, Debian 13's Mesa 25.0.7 was replaced from `trixie-backports`, and the non-free media
driver added for AV1/Quick Sync (components `main contrib non-free non-free-firmware`):

```sh
apt-get -t trixie-backports install --no-install-recommends \
  libegl-mesa0 libgbm1 libgl1-mesa-dri libglx-mesa0 mesa-libgallium \
  mesa-va-drivers mesa-vdpau-drivers mesa-vulkan-drivers
apt-get install --no-install-recommends intel-media-va-driver-non-free libmfx-gen1.2
```

## Evidence
The desktop built 2026-11-24 (metapackage, then purging the same extras afterwards) was used daily; `vainfo`
lists H264/HEVC/VP9/AV1 decode on the Arc, `eglinfo` shows the Arc as renderer. The one-command form above
was checked by dry run in a fresh `images:debian/13` container (2026-12-17): 1305 packages, ~2.7 GB, no errors,
none of the excluded ones. What stays big: QtWebEngine, `ibus-data` (required by `plasma-desktop`) and Samba
libraries (required by `kio-extras`).

## Caveats
This Debian container was later replaced by the Fedora one (EXP-0041). Reason for the switch: Debian 13's Plasma is older, and so is its KRDP,
which had many bugs. Fedora 44 ships the latest Plasma, compatible with the latest KRDP. If remote
desktop into the container matters (EXP-0048), prefer a distribution with a current Plasma.

## Open

## Confirmations
