---
id: EXP-0057
title: Brave on Linux Wayland with Intel Arc - WebGPU sites get no adapter until --enable-unsafe-webgpu; ANGLE Vulkan breaks WebGL 2
steps: [09]
tags: [brave, chromium, webgpu, webgl2, pci:8086:56a6, pci:8086:3e92, intel-arc, a310, dg2, uhd-630, mesa, anv, vaapi, iHD, wayland, angle, desktop-container]
environment: {host_os: Debian 13, kernel: 7.3-zabbly, guest_os: Fedora 44 container, mesa: 26.2.8, brave: 1.8x Chromium 159, plasma: Wayland, gpu: Arc A310 + UHD 630}
status: workaround
confidence: observed-once
applies_if: "a Chromium-based browser on Linux Wayland should run WebGPU (or WebGL 2) on Intel Arc, especially with a second Intel GPU"
author: original-setup
date: 2026-12-20
contradicts: []
superseded_by: []
---

## Symptom
A WebGPU game in Brave failed with:

`Graphics startup failed: no WebGPU adapter. Check Chrome graphics acceleration, chrome://gpu and GPU drivers.`

`brave://gpu` already showed **WebGPU: Hardware accelerated** and Dawn listed `Intel(R) Arc(tm) A310 Graphics (DG2)` as **Available**. `navigator.gpu.requestAdapter()` was still `null` for https pages.

Forcing ANGLE Vulkan (`--use-angle=vulkan`) then made a WebGL 2 test say the browser has no WebGL 2; `brave://gpu` logged many `GL_INVALID_OPERATION: glClear` and sampler-type mismatches.

## Cause
- Linux Chromium can enumerate a Dawn Vulkan adapter on Intel gen 12+ (Arc A310, `8086:56a6`) and still not hand it to sites until `--enable-unsafe-webgpu`.
- A second GPU, Intel UHD 630 (`8086:3e92`, Coffee Lake, not in Chrome's default Linux WebGPU set), is also listed by Dawn. Without `MESA_VK_DEVICE_SELECT`, a page can land on the iGPU.
- `--enable-features=Vulkan` turns on the **compositor** Vulkan backend (`GaneshVulkan`). That is separate from Dawn. Ozone Wayland logs `'--ozone-platform=wayland' is not compatible with Vulkan` but compositing still ran.
- `--use-angle=vulkan` puts WebGL on ANV. WebGPU then works without the GL-interop bridge, but WebGL 2 contexts misbehave (format/sampler errors). `--use-angle=gl` keeps WebGL 2 on Mesa OpenGL ES 3.2; Dawn still uses Vulkan for WebGPU.
- `chrome://gpu` line **WebGPU interop** is `webgpu_on_vk_via_gl_interop` (Dawn Vulkan sharing with a GL compositor). With GaneshVulkan it stays Disabled; that is not "WebGPU off".
- Skia Graphite (`--enable-features=SkiaGraphite`) is refused on Linux Wayland: `Enabling Graphite on a not-yet-supported platform is disallowed for safety`.
- **Relaunch** from `chrome://flags` starts Brave with `--restart` and **drops** argv such as `--enable-unsafe-webgpu`. Leave those flags at Default and fully quit, then start from the desktop file.

## Fix / workaround
Userspace already needed by the desktop (EXP-0041): `mesa-vulkan-drivers`, `mesa-dri-drivers`, `libva`, `intel-media-driver` (iHD), `intel-gmmlib`. Brave ships ANGLE, Dawn and Skia.

Install Brave from the vendor RPM/DEB repo (not Flatpak: it may not see `/dev/dri` the same way). Then install the wrapper and flags from [reference/container/brave](../reference/container/brave/):

1. Copy [brave-flags.conf](../reference/container/brave/brave-flags.conf) to `/etc/brave-flags.conf`.
2. Write `/etc/brave-gpu.env` from the **display** GPU (not `<other-gpu>`):

```sh
render=$(readlink -f /dev/dri/by-path/pci-<gpu>-render)
sys=/sys/class/drm/${render##*/}/device
vid=$(sed 's/0x//' "$sys/vendor")
did=$(sed 's/0x//' "$sys/device")
# Fedora: LIBVA_DRIVERS_PATH=/usr/lib64/dri-nonfree
# Debian: LIBVA_DRIVERS_PATH=/usr/lib/x86_64-linux-gnu/dri
printf '%s\n' \
  "MESA_VK_DEVICE_SELECT=${vid}:${did}" \
  "LIBVA_DRIVER_NAME=iHD" \
  "LIBVA_DRIVERS_PATH=/usr/lib64/dri-nonfree" \
  "BRAVE_RENDER_NODE=${render}" \
  > /etc/brave-gpu.env
```

3. Install [brave-with-gpu](../reference/container/brave/brave-with-gpu) as `/usr/local/libexec/brave-with-gpu` (`chmod 755`). Copy `/usr/share/applications/brave-browser.desktop` (and `com.brave.Browser.desktop` if present) to `/usr/local/share/applications/` and set every `Exec=` to `/usr/local/libexec/brave-with-gpu` (keep `%U` / `--incognito`).
4. Keep **all** related `brave://flags` at Default (`#enable-unsafe-webgpu`, `#ignore-gpu-blocklist`, `#enable-webgpu-developer-features`, `#enable-zero-copy`, `#enable-vulkan`, `#use-angle`, `#force-enable-webgpu-interop`, `#skia-graphite`). The wrapper owns them. Do not use Relaunch on the flags page; fully quit and start from the menu.
5. Do **not** set `--use-angle=vulkan` or `#force-enable-webgpu-interop` on this machine if WebGL 2 must work.

`--enable-unsafe-webgpu` lets every site request a real GPU adapter (security trade). Hardware HEVC **decode** is already in VA-API; Chromium still does not list HEVC **encode** to the web stack.

## Evidence
Fedora 44 container, KDE Wayland, Mesa 26.2.8, Brave Chromium 159, Arc A310 (`render` node of `pci-0000:03:00.0`) plus UHD 630 (`pci-0000:00:02.0`), both nodes passed into the container.

| Launch | `brave://gpu` | Result |
|---|---|---|
| stock (empty flags) | WebGPU HW, Dawn Arc Available, `requestAdapter()` null | game: no WebGPU adapter |
| `--enable-unsafe-webgpu` + `--enable-features=Vulkan` | GaneshVulkan, ANGLE_OPENGL, Arc ACTIVE | game starts |
| plus `--use-angle=vulkan` | `ANGLE_VULKAN`, encode HW, interop blocklist gone | WebGL 2 test fails; GL_INVALID_OPERATION spam |
| `--use-angle=gl` + unsafe WebGPU + VA-API encode features, flags UI Default | `ANGLE_OPENGL`, WebGPU HW, encode H.264/VP9/AV1, zero-copy, empty `--flag-switches-begin/end` | WebGL 2 and WebGPU both usable |
| in-app flags Relaunch (`--restart`) | dropped `--enable-unsafe-webgpu` and `--ignore-gpu-blocklist` | GL-interop blocklist returned |

`vainfo --display drm --device <display-render>`: iHD 26.1.5, HEVC encode present in VA-API, not in Chrome's encode table.

## Caveats
`--enable-unsafe-webgpu` is a developer flag. Compositor Vulkan on Wayland is unsupported by Chromium (warning only here). Graphite, WebNN, DRM display compositor and Chrome HEVC encode cannot be turned on with flags on this OS. NVIDIA/AMD Linux WebGPU defaults differ; do not copy `--use-angle=vulkan` from Intel ANV notes if WebGL 2 matters.

## Open
Not tested: Debian guest, Flatpak Brave, `#force-webgpu-adapter`, X11 ozone (`--ozone-platform=x11`) for Graphite.

## Confirmations
