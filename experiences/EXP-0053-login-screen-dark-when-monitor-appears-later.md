---
id: EXP-0053
title: Desktop container's login screen stays dark when the monitor appears after it started (KVM switch, monitor off) - turn it on with a udev rule and xrandr
steps: [09]
tags: [sddm, xorg, x11-greeter, hotplug, kvm-switch, hdmi, xrandr, udev, monitor, desktop-container, fedora]
environment: {host_os: Debian 13, guest_os: Fedora 44 container, sddm: 0.21.0, gpu: Intel Arc A310 (i915), incus: "7.7"}
status: fixed
confidence: reproduced
applies_if: "the desktop container uses SDDM's X11 login screen and the monitor can be absent when the container starts (KVM/HDMI switch on another computer, monitor off, cable unplugged)"
author: original-setup
date: 2026-12-18
contradicts: []
superseded_by: []
---

## Symptom
The desktop container starts in desktop mode while the monitor is switched to another computer (KVM
switch) or off. Switched back, the screen stays black. SDDM's login screen runs (`loginctl` shows a
`greeter` session on tty2), the kernel shows the connector `connected`, but the output stays
`enabled=disabled dpms=Off` (`/sys/class/drm/card*-HDMI-*/`). Xorg's log from the start:
```
(II) modeset(0): Output HDMI-6 disconnected
(WW) modeset(0): No outputs definitely connected, trying again...
```
Restarting SDDM (`systemctl restart sddm` in the container) brings the login screen up at once.

## Cause
Xorg probes the outputs when it starts. With the monitor absent it finds none and lights nothing. When the
monitor comes back, Xorg learns about it (the container's udev receives the GPU's hotplug event), but on
X11 a client must turn a new output on (in a Plasma session that's KScreen). SDDM's X11 login screen has
none, so the output stays off. The Plasma session itself runs on Wayland, where KWin turns new monitors on.

The KVM switch used here keeps the EDID, so `/sys/class/drm/.../status` still read `connected` while it was
on the other computer; that was the last known state. An active probe (Xorg's start) returned
`disconnected`. The switch also disconnects the monitor's USB hub, and with it keyboard and mouse.

## Fix / workaround
In the container: when the GPU reports a connector change, run `xrandr --auto` on SDDM's X display.
```sh
dnf install xrandr                    # Debian: x11-xserver-utils
```
- [ct-greeter-monitor-on](../reference/container/ct-greeter-monitor-on) → `/usr/local/bin/greeter-monitor-on`
  (0755): finds the Xorg started by SDDM (`-auth /run/sddm/...`), runs `xrandr --auto` on its display, logs
  with `logger -t greeter-monitor-on`;
- [ct-greeter-monitor-on.service](../reference/container/ct-greeter-monitor-on.service) →
  `/etc/systemd/system/greeter-monitor-on.service` (oneshot);
- [ct-90-greeter-monitor-on.rules](../reference/container/ct-90-greeter-monitor-on.rules) →
  `/etc/udev/rules.d/90-greeter-monitor-on.rules`: on `ACTION=="change", SUBSYSTEM=="drm", ENV{HOTPLUG}=="1"`
  starts the service;
- `systemctl daemon-reload; udevadm control --reload`.

## Evidence
2026-12-18, switch on the other computer, container started in desktop mode: Xorg logged `HDMI-6
disconnected`, the screen stayed dark. Switched back: the rule fired (`greeter-monitor-on.service` started
1 s after the switch), the log shows `xrandr --auto on :0`, the output became `enabled dpms=On` and the login
screen appeared. Without the fix, the same sequence left the output off until SDDM was restarted. Flipping the
switch away and back inside a logged-in Plasma (Wayland) session: the screen came back by itself (KWin).

## Caveats
- **Not a fix: SDDM's Wayland login screen** (`sddm-wayland-plasma`, `DisplayServer=wayland`, KWin as
  compositor). KWin would turn new monitors on, but SDDM 0.21 starts the Wayland login screen on the VT that
  is active at that moment instead of opening a new one: in the container it landed on tty1, the host's own
  console with its login prompt. Keep the X11 login screen on tty2.
- `sddm-x11` and `sddm-wayland-plasma` conflict (`sddm-greeter-displayserver`): switching needs `dnf swap`.
- SDDM reads every file in `/etc/sddm.conf.d/`, not only `*.conf`: a backup copy there overrides the original.
- On Fedora 44 `/usr/local/sbin` is a link to `bin`.
- Don't run `sddm --version` to check the version: SDDM 0.21 has no such option and starts a second instance.
- After login, SDDM's Xorg keeps running on tty2; the helper also runs there on a switch flip and changes
  nothing visible (the Wayland session owns the screen). Tested: fine.

## Open

## Confirmations
