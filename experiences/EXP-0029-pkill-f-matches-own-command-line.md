---
id: EXP-0029
title: "pkill -f / pgrep -f <pattern>" matches the agent's own shell when the pattern is in its command line
steps: [00]
tags: [agent, shell, pkill, pgrep, automation]
environment: {host_os: Debian 13}
status: fixed
confidence: reproduced
applies_if: "an agent runs pkill -f or pgrep -f inside a 'bash -c' / 'incus exec -- sh -c' command that contains the pattern"
author: original-setup
date: 2026-12-15
contradicts: []
superseded_by: []
---

## Symptom
`pkill -f <pattern>` killed the agent's own shell; `pgrep -f <pattern>` always reported
"running" so a wait loop never ended.

## Cause
The wrapping shell's command line contains the pattern.

## Fix / workaround
Match the process name (`pgrep -x name`, `ps -u <user> -o comm | grep ^name`) or use the PID.

## Evidence

## Caveats

## Open

## Confirmations
