# 11 Windows cleanup and preparation

## Goal
A lean, quiet Windows for gaming and desktop use, with every change recorded so it can be
repeated or undone.

## Applies when / skip when
- Skip entirely without a Windows VM.
- After steps 03–04 (driver policy first, so Windows Update doesn't fight the GPU driver).

## Inputs
| Variable | How to find it |
|---|---|
| User SID / profile | `Get-CimInstance Win32_UserProfile | ? { -not $_.Special } | select SID,LocalPath` |
| Edition | `(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion').EditionID` (RDP needs Pro) |

Run commands as SYSTEM through the agent (`incus exec <vm> -- powershell ...`). For anything in the
user's session use a scheduled task as the user with files in `C:\Users\Public`
([EXP-0026](../experiences/EXP-0026-user-scheduled-task-cannot-read-windows-temp.md)).

## Steps
Take a snapshot first: `incus snapshot create <vm> pre-cleanup`. Items marked **(approval)**
can't be undone inside Windows; get the operator's OK first.

| # | Item | How | Note |
|---|---|---|---|
| 1 | Windows Update: install everything, reboot until nothing is pending | Settings or `UsoClient`; check `Get-WinEvent -LogName Setup` | |
| 2 | GPU driver block | `DenyDeviceIDs` for the GPU ([EXP-0007](../experiences/EXP-0007-windows-update-replaces-gpu-driver.md)) | done in step 04 |
| 3 | Microsoft account → local account (optional) | **Ask the operator** whether they want to sign out of the online Microsoft account and use a local account. If yes, they do it themselves in the VM: Settings → Accounts → Your info → "Sign in with a local account instead" | needs their password; the files and apps stay; OneDrive and Store purchases need the Microsoft account again when used |
| 4 | Debloat (optional) **(approval)** | e.g. Win11Debloat, run in the user's session; review its app list with the operator first. Ours: [win11debloat-settings.json](../reference/windows/win11debloat-settings.json) (25 apps removed, 29 tweaks, a restore point first) | save `%LOCALAPPDATA%\Win11Debloat\LastUsedSettings.json`, its registry backup and log |
| 5 | Remove WinRE **(approval)** | `prep.ps1 -RemoveWinRE`: disable, delete recovery partition, extend C:, delete `Winre.wim` | Incus snapshots replace it |
| 6 | Hibernate and Fast Startup off | `prep.ps1 -DisableHibernate` | required for a shared NTFS disk; recommended anyway for a VM |
| 7 | Page file | `prep.ps1 -PageFileMB 4096`: fixed, on C: only | applies after a restart |
| 8 | Services | disable what the operator doesn't need; record the start types before and after | ours: `SysMain`, `WSearch`, `Spooler` disabled |
| 9 | Remote Desktop (headless use) | `prep.ps1 -EnableRDP` (NLA on, firewall group) | reachable on the VM's network only; forward a port to expose it |
| 10 | Small memory dumps | `CrashDumpEnabled=3` | |
| 11 | Power plan | High performance | |
| 12 | Disk TRIM schedule | disable `\Microsoft\Windows\Defrag\ScheduledDefrag`, add a weekly idle-only `defrag C: /L /O` task | avoids a long TRIM during use |
| 13 | Data disks | online, fixed letters ([EXP-0021](../experiences/EXP-0021-windows-disk-offline-policy-after-detach.md)) | |
| 14 | Clean up (component store: **approval**) | Downloads (installers), leftover vendor folders, component store (`DISM /Online /Cleanup-Image /StartComponentCleanup /ResetBase`: installed updates can't be removed afterwards) | |
| 15 | Snapshot the finished state | `incus snapshot create <vm> prepared` | |

[prep.ps1](../reference/windows/prep.ps1) covers items 5, 6, 7 and 9; each part runs only when its switch is given.

## Verify
```sh
incus exec <vm> -- powershell -NoProfile -Command "reagentc /info | findstr /i status; powercfg /a; Get-CimInstance Win32_PageFileSetting | select Name,InitialSize,MaximumSize; Get-Service SysMain,WSearch,Spooler,TermService | select Name,Status,StartType"
```

## Rollback
`incus snapshot restore <vm> pre-cleanup` (read step 12 first: it restores the instance config too).
Win11Debloat's registry backup undoes its registry changes.
Our Win11Debloat settings, to review with the operator before reusing them:
- removed apps include the Camera app, Photos, Phone Link, OneDrive, Teams, Outlook, Xbox app and Game Bar
  overlay; keep the ones the operator uses (the Camera app is needed to test a webcam);
- `DisableDriverUpdates` stops **all** driver updates through Windows Update, on top of step 04's
  per-device block for the GPU (`DenyDeviceIDs`); leave it off if other drivers should still come from Windows Update;
- `DisableAnimations` already covers most visual effects.

## Known experiences
- [EXP-0007](../experiences/EXP-0007-windows-update-replaces-gpu-driver.md): check if Windows Update offers GPU drivers
- [EXP-0021](../experiences/EXP-0021-windows-disk-offline-policy-after-detach.md): check if a data disk is offline
- [EXP-0026](../experiences/EXP-0026-user-scheduled-task-cannot-read-windows-temp.md): check if a user-session script fails with -196608
