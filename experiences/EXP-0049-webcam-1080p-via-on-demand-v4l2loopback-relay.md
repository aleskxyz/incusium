---
id: EXP-0049
title: A UVC webcam gives browsers only 640x480 (raw); an on-demand MJPEG relay into v4l2loopback gives 1080p30
steps: [01, 09]
tags: [webcam, uvc, usb:1d6c:0103, mjpeg, v4l2loopback, dkms, gstreamer, vaapi, pipewire, desktop-container]
environment: {host_os: Debian 13, kernel: 7.3-zabbly, guest_os: Fedora 44 container, v4l2loopback: 0.15.4}
status: fixed
confidence: reproduced
applies_if: "a webcam offers its high resolutions only as MJPEG (v4l2-ctl --list-formats-ext) and apps pick the raw format"
author: original-setup
date: 2026-11-24
contradicts: []
superseded_by: []
---

## Symptom
Browsers and video-call apps got 640x480 from the webcam: its raw (YUYV) formats stop at 640x480@30;
1080p30 exists only as MJPEG, which those apps don't choose.

## Cause
USB 2.0 bandwidth: uncompressed 1080p doesn't fit, so the camera offers it only compressed.

## Fix / workaround
An on-demand virtual camera "HD Webcam" (`/dev/video10`):

```
webcam (MJPEG 1080p30) -> hdcam-relay (VA-API JPEG decode) -> v4l2loopback /dev/video10 (YUYV 1080p30) -> apps
```

- **Host**: the `v4l2loopback` module via DKMS. Debian 13's `v4l2loopback-dkms` 0.15.0 doesn't build on kernel 7.x;
  0.15.4 does (Debian forky's `.deb`, or the upstream release github.com/umlaeute/v4l2loopback v0.15.4 via `dkms install`).
  `sudo apt-get install --no-install-recommends dkms gcc ./v4l2loopback-dkms_0.15.4-2_all.deb` (`gcc` is only a Recommends of dkms).
  Options [modprobe-v4l2loopback.conf](../reference/host/modprobe-v4l2loopback.conf)
  (`devices=1 video_nr=10 card_label="HD Webcam" exclusive_caps=1`), loaded at boot by
  [modules-load-v4l2loopback.conf](../reference/host/modules-load-v4l2loopback.conf).
- **Container** (`c 81:*` already allowed in `raw.lxc`), all in [reference/container/webcam](../reference/container/webcam/):
  - udev [90-v4l-passthrough.rules](../reference/container/webcam/90-v4l-passthrough.rules) creates/removes `/dev/videoN` on hotplug
    (a privileged container's udev doesn't create nodes); the real webcam gets group `camraw`, the loopback `video`;
  - [71-hide-raw-webcam.rules](../reference/container/webcam/71-hide-raw-webcam.rules): no logind ACL for the user on the raw webcam,
    so apps see only "HD Webcam";
  - `groupadd --system camraw`; GStreamer (Fedora: `gstreamer1-plugins-bad-free gstreamer1-plugins-good`; Debian:
    `gstreamer1.0-tools gstreamer1.0-plugins-bad`);
  - [hdcam-relay](../reference/container/webcam/hdcam-relay) → `/usr/local/bin/`, [hdcam-relay.service](../reference/container/webcam/hdcam-relay.service)
    → `/etc/systemd/system/`, `systemctl enable --now hdcam-relay`. Idle: camera off. When an app starts streaming (v4l2loopback
    client-usage event) it runs `v4l2src ! jpegparse ! vajpegdec ! vapostproc` into `/dev/video10`; on stop camera off, black frame.
    Falls back to CPU `jpegdec` after 2 failed starts;
  - PipeWire name: [51-hd-webcam-name.conf](../reference/container/webcam/51-hd-webcam-name.conf) → `/etc/wireplumber/wireplumber.conf.d/`.

The webcam's microphone needs nothing (it is in `/dev/snd`).

## Evidence
1920x1080 @ 30 fps in the browser; ~9 % of one core while streaming, 0 % idle. Checks:
`/sys/devices/virtual/video4linux/video10/name` = "HD Webcam"; `hdcam-relay` log "ready: /dev/video10 offers 1920x1080 YUYV; webcam idle until an app streams".

## Caveats
- Without the module on the host, `hdcam-relay` restarts in a loop ("/dev/video10 missing").
- A running Plasma session lists the new camera after the next login or `systemctl --user restart wireplumber`.
- GStreamer's own `v4l2src` on `video10` doesn't trigger the relay; browsers and PipeWire do.
- While the Windows VM has the webcam (step 06), the relay finds none and logs it; it works again after the VM stops.
- The relay also works with the container's headless profile: the webcam (`c 81:*`, raw.lxc) and the render node used for decoding
  are on the instance, not in the desktop profile.
- A `.deb` taken from a newer Debian release doesn't update by itself.

## Open

## Confirmations
- 2026-12-17, original-setup: retested on the same machine (Fedora 44 container, headless profile): a client reading "HD Webcam" for 8 s started the relay ("webcam ON ... MJPEG 1920x1080@30 -> YUYV, VA-API iGPU decode"), got 214 frames of 1920x1080 at 26.5 fps average including the webcam's start-up, real image content; the webcam went OFF when the client stopped.
