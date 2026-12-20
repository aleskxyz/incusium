# Incusium

**Multiple OSes on One PC at Bare-Metal Speed, Without Rebooting**

Incusium turns a single Linux PC into a host that runs **Windows 11 with the real GPU** at close to native speed
for games and a **full KDE Plasma desktop** at native speed on the same monitor, keyboard and mouse, one at a time, switched with one command
and without rebooting the host. The host itself stays a quiet Incus server you manage over SSH.

The guide is written to be replayed by an **AI agent** on someone else's machine, with a human (the
operator) approving the risky steps. Every part except the host is optional.

## What you get

Windows or the Linux desktop uses the monitor, never both at once; the other can run in the background.
Every guest is optional.

| Feature | What it gives you | Step |
|---|---|---|
| **Windows 11 VM with GPU passthrough** | The real GPU, its HDMI/DP audio, USB devices and Bluetooth inside Windows, on the real monitor; vendor driver protected from Windows Update | 03–06 |
| **Linux desktop container** | KDE Plasma (Fedora or Debian) on the same GPU and monitor at native speed, lean package set, can't suspend or reconfigure the host | 09 |
| **Desktop and headless modes** | Each guest runs either on the monitor (desktop) or in the background (headless: RDP, SSH, web UI) with its own RAM cap | 08 |
| **`incusium` command** | `incusium win11 desktop`, `incusium fedora headless`, `incusium win11 stop`, `incusium`: start in a mode, refuse conflicts, show what runs where | 08 |
| **Device watcher** | Gives the GPU, USB devices and Bluetooth back to the host when a guest stops; stops and starts host services around it; fully event-driven, hooks are plain scripts | 07 |
| **Shared games disk** | One NTFS volume for Steam libraries of Windows and Linux (Proton), attached to whichever side runs | 10 |
| **Windows cleanup** | Debloat, updates under control, WinRE, page file, hibernation, RDP, optional local account, all scripted | 11 |
| **Extras in the container** | 1080p webcam for every app, Docker in its own network, RDP into the running Plasma session (KRDP), Brave with WebGPU/WebGL 2 on the display GPU | 09 |
| **AI agent sandboxes** | [Coi](https://github.com/coipond/coi) in the Linux desktop runs Claude Code, Codex and other agents in throwaway containers on your projects; sandboxes live in one restricted Incus project and reach the internet but not your LAN | 13 |
| **Networking** | Private NAT network, LAN addresses for guests (also on a **Wi-Fi** host, via proxy ARP), optionally an **OpenWrt VM** as router of the private network | 02 |
| **Maintenance** | Snapshots and their pitfalls, thin-pool health and repair, update routine | 12 |

## Performance first

The setup is built for speed on the guest you're using, and for a host that costs almost nothing.

- **Linux desktop = bare-metal speed.** A container is not a VM: Plasma and games run on the host's
  kernel, and the GPU, input and sound are used directly through the host's own drivers. Nothing is
  emulated or translated.
- **Windows = close to bare metal.** The CPU runs with hardware virtualization (KVM) on all threads;
  the GPU is passed through whole (VFIO) and runs the vendor's own driver with its full VRAM window
  (Resizable BAR); USB devices and Bluetooth are passed as real devices; disk and network are VirtIO.
- **Lean guests.** The Linux desktop installs KDE as a collection minus what a container doesn't need;
  Windows is debloated, with hibernation, WinRE and background extras removed. Less disk, RAM and CPU
  spent on things nobody uses.
- **A thin host.** Debian with Incus and nothing else: no desktop, no display server, no extra services.
  While a guest runs, the host is close to idle.

### Measured on our machine

| Component | RAM | CPU | Disk |
|---|---|---|---|
| Host: Debian 13 + Incus | 453 MiB (Incus 181 MiB) | < 1 % | 6.9 GB |
| Linux desktop: Fedora 44, Plasma session | 1.45 GiB (663 MiB without file cache) | 0.1 % | 7.0 GB |
| Windows 11 VM | 2.4 GiB | 1 % | 30.8 GiB |
| OpenWrt VM | 218 MiB | — | 56 MiB |

## How switching works

Only one guest owns the monitor at a time; both can run at once if one is headless.

- `incusium win11 desktop`: before the start the device watcher stops the GPU control daemon and releases
  Bluetooth from the host; Incus starts the VM with the GPU, HDMI audio, USB devices and Bluetooth;
  USB ports whose devices dropped during the start are re-plugged.
- Shutting Windows down (or `incusium win11 stop`): the watcher gives the GPU, audio, Bluetooth and USB back
  to the host drivers, restarts the GPU control daemon and reactivates the games volume. The host is
  ready for the Linux desktop or the next VM start.
- `incusium fedora desktop` / `incusium fedora stop`: the container uses the GPU and input through the host's
  drivers, so nothing has to be handed over.
- Never start both in desktop mode: they need the same GPU. `incusium` only refuses to start an instance
  that already runs in another mode; it doesn't check the other guest.

## How the guide is built

Steps 00–02 set up the host and Incus; 03–06 the Windows VM and its devices; 07–08 the device watcher,
profiles and `incusium`; 09 the Linux desktop; 10 the shared games disk; 11 Windows cleanup; 12 maintenance;
13 AI agent sandboxes.
Optional parts are skipped as a whole.

Each step has the same parts: goal, when to skip, inputs, steps, **verify**, rollback, and the
**known experiences** to check.

**Experiences** are what we learned on real hardware, one file each: the exact symptom and error text,
cause, fix, evidence, and an `applies_if` condition. The steps stay general; the experiences hold the
vendor-specific fixes, so an agent on other hardware can tell which ones apply.

## Requirements

- A PC with IOMMU (Intel VT-d / AMD-Vi) and a GPU that can be passed through; a second GPU is **not**
  needed (the host runs headless while Windows has the GPU).
- A Linux host you can reach over **SSH from another machine**: when Windows comes up, the monitor,
  keyboard and mouse are gone from the host. The guide never relies on a local console.
- Incus (tested with 7.7), a recent kernel (tested with 7.3), LVM thin, ZFS or btrfs storage.

## Start

1. **Agents:** read [AGENTS.md](AGENTS.md) first.
2. Read [guide/00-overview.md](guide/00-overview.md): decide what to build, run the fact sheet, fill in the variables.
3. Go through the steps in order; skip the parts you don't want.
4. When something new happens, add an experience ([CONTRIBUTING.md](CONTRIBUTING.md)).

## Layout

| Path | What |
|---|---|
| [AGENTS.md](AGENTS.md) | rules for an AI agent replaying the guide |
| [guide/](guide/00-overview.md) | the main flow, steps 00–13, general and vendor-neutral where possible |
| [experiences/](experiences/INDEX.md) | one file per lesson learned: symptom, cause, fix, evidence, when it applies |
| [reference/](reference/) | working configs and scripts the steps and experiences use (anonymised) |
| [templates/](templates/) | templates for new steps and experiences |
| [CONTRIBUTING.md](CONTRIBUTING.md) | how to add, confirm or supersede experiences; versioning |
| [CHANGELOG.md](CHANGELOG.md), [VERSION](VERSION) | what changed in each version; the current version |
| [tools/check.py](tools/check.py) | checks experiences and links, rebuilds `experiences/INDEX.md` |

## Status of the evidence

The experiences come from one machine so far: Intel i7-8700, Intel Arc A310, Intel AX200, Debian 13,
Zabbly kernel 7.3, Incus 7.7, Windows 11 Pro build 26300, Fedora 44 with Plasma 6.8. Treat
vendor-specific fixes as hypotheses on other hardware until someone confirms them there.

## Versioning

The current version is in [VERSION](VERSION), and [CHANGELOG.md](CHANGELOG.md) lists what changed. Versions
follow [Semantic Versioning](https://semver.org/): a **major** version means a machine set up with an older
version needs changes (read the changelog first), a minor one adds steps or experiences, a patch fixes or
confirms. Releases are git tags `vX.Y.Z`; each has a GitHub release page with its changelog.

## License

[GNU General Public License v3.0](LICENSE) (GPL-3.0-or-later).
