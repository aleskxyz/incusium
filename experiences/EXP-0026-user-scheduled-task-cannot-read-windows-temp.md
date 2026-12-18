---
id: EXP-0026
title: A script run as the logged-in user (scheduled task) can't read C:\Windows\Temp; use C:\Users\Public
steps: [11]
tags: [windows-11, incus-agent, scheduled-task, permissions, automation]
environment: {guest_os: Windows 11 Pro 26300, incus: 7.7}
status: fixed
confidence: reproduced
applies_if: "you push a script with 'incus file push' and run it in the user's session through a scheduled task"
author: original-setup
date: 2026-12-15
contradicts: []
superseded_by: []
---

## Symptom
Task result `-196608` (0xFFFD0000). With output redirected:
`The argument 'C:\Windows\Temp\x.ps1' to the -File parameter does not exist.`

## Cause
The Incus agent runs as SYSTEM, so pushed files are fine for SYSTEM. A task running as the user
(`New-ScheduledTaskPrincipal -UserId <user> -LogonType Interactive`) can't list or read other
users' files in `C:\Windows\Temp`.

## Fix / workaround
Put the script and its output in `C:\Users\Public`. Run `cmd /c powershell ... > out.txt 2>&1`
to see errors. Delete the task and files afterwards.

## Evidence
Same script ran with result 0 from `C:\Users\Public`.

## Caveats

## Open

## Confirmations
