---
id: EXP-0052
title: "incus network create / snapshot create hang forever in an agent's shell - they read YAML from stdin when it isn't a terminal"
steps: [00, 02, 12]
tags: [agent, shell, automation, incus-cli, stdin, hang]
environment: {host_os: Debian 13, incus: "7.7"}
status: workaround
confidence: observed-once
applies_if: "an AI agent or script runs incus commands with a stdin that is not a terminal and never closes (e.g. a socket)"
author: original-setup
date: 2026-12-18
contradicts: []
superseded_by: []
---

## Symptom
`incus network create <br> ipv4.address=none ...` (and once `incus snapshot create <vm> <name>`) never
returns. `incus operation list` shows no operation, the daemon logs nothing, the object isn't created; the
client process sleeps in `futex_do_wait` with fd 0 a socket.

## Cause
Several `incus ... create` commands read a YAML definition from stdin when stdin is not a terminal. An agent's
shell may give commands a stdin that is a socket which never reaches end-of-file, so the client waits forever
before sending anything.

## Fix / workaround
Give incus commands an empty stdin in scripts: `incus network create ... </dev/null` (or `: | incus ...`).
Kill a hung client by its PID; nothing was created, so just run it again.

## Evidence
2026-12-18: the same `incus network create` hung for 6 minutes inside a script and finished at once with
`</dev/null`. A stuck `incus snapshot create` earlier the same night (also no operation on the server) ran in seconds
when repeated; probably the same cause, not verified.

## Caveats
Not every incus command reads stdin; `</dev/null` is harmless for all of them except those you mean to feed
(`incus exec` with piped input, `incus file push -`, `incus config edit < file`).

Commands whose `--help` (Incus 7.7) shows reading YAML from stdin: `create`/`init`, `launch`, `profile create`,
`storage volume create`, `snapshot create`; `network create` was seen hanging.

## Open
Whether the `snapshot create` hang had this cause.

## Confirmations
