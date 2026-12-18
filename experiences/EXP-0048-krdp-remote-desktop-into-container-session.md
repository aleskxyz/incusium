---
id: EXP-0048
title: KRDP into the container's Plasma shares the running session; auto-login leaves its KWallet locked
steps: [09]
tags: [krdp, rdp, remote-desktop, kwallet, sddm, kde, fedora, desktop-container]
environment: {guest_os: Fedora 44 container, plasma: 6.8.4}
status: workaround
confidence: reproduced
applies_if: "you want RDP into the desktop container's KDE session"
author: original-setup
date: 2026-12-12
contradicts: []
superseded_by: []
---

## Symptom
- No RDP login screen: KRDP needs a logged-in Plasma session.
- "System user" login (Linux account) needs a plaintext password, so no NLA; Windows `mstsc` then sends none and is rejected.
- With auto-login, KRDP users can't log in: their passwords are in KWallet, which stays locked; log:
  `ntlm_fetch_ntlm_v2_hash: Could not find user in SAM database`.
- With `ExclusiveMode=true` in `~/.config/krdpserverrc` the local screen goes blank and an SDDM greeter appears on another VT
  when a client connects (expected, nothing broken).

## Cause
KRDP shares the running session and keeps its own users in KWallet.

## Fix / workaround
`dnf install krdp` (not in Discover), System Settings → Remote Desktop, add a **KRDP user** (works with NLA, H.264 via
`h264_vaapi`). Log in normally (not auto-login) so KWallet is unlocked. With the shared host network it listens on the
host's address, port 3389, for the whole LAN (no firewall in the container); a Windows VM with RDP needs another port or address.

## Evidence
Tested 2026-12-12 with NLA and H.264.

## Caveats
Use a current Plasma and KRDP: Debian 13's older KRDP had many bugs, which is why the desktop container
moved to Fedora 44 (EXP-0041, EXP-0042).
Debug log: `QT_LOGGING_RULES=org.kde.krdp*.debug=true` in a user drop-in for `app-org.kde.krdpserver.service`.

## Open

## Confirmations
