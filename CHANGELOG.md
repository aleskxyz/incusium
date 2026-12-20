# Changelog

All notable changes to Incusium. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html) as described in
[CONTRIBUTING.md](CONTRIBUTING.md#versioning-and-changelog). The current version is in [VERSION](VERSION).

## [Unreleased]

## [1.1.0] - 2026-12-20

### Added
- Step 09: optional Brave install with a cmdline-only GPU wrapper (WebGPU on Intel Arc without breaking WebGL 2), EXP-0057, `reference/container/brave/`.

## [1.0.0] - 2026-12-18

First release.

### Added
- Steps 00–13:
  - host prerequisites, Incus install and networking (private NAT network, LAN addresses on a Wi-Fi host
    via proxy ARP, optional OpenWrt router VM, web UI);
  - Windows 11 VM with GPU, HDMI audio, USB and Bluetooth passthrough;
  - `incus-devwatch` device watcher, desktop and headless profiles, the `incusium` command;
  - KDE Plasma desktop container (Fedora or Debian) with webcam relay, KRDP and Docker in its own network
    namespace;
  - shared NTFS games disk, Windows cleanup, snapshots and maintenance;
  - AI coding agents in sandboxes with Coi (step 13).
- 48 experiences (EXP-0001–EXP-0056), anonymised reference configs and scripts, templates for steps and
  experiences, `tools/check.py`.
- AGENTS.md with the rules for replaying agents, CONTRIBUTING.md, GPL-3.0-or-later license.
- Versioning: `VERSION`, this changelog, and a GitHub workflow that publishes a release with the version's
  changelog section when a tag `vX.Y.Z` is pushed.

[Unreleased]: https://github.com/aleskxyz/incusium/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/aleskxyz/incusium/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/aleskxyz/incusium/releases/tag/v1.0.0
