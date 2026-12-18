# 03 Windows VM

## Goal
A Windows 11 VM in Incus with TPM, VirtIO devices and the Incus agent, so it can be managed
with `incus exec`.

## Applies when / skip when
- The Windows VM is optional: **ask the operator**. Without it, skip steps 03–06 and 11; step 10
  (games disk) needs it too.
- Skip if the VM exists; check the "Required settings" list anyway.

Note: our own VM was installed before the records behind this guide began, so this step is the
standard Incus procedure and is not backed by our experiences beyond the agent and autostart
notes. Tested Incus version: 7.7; older versions (e.g. 6.0 LTS) may differ in the agent and
Windows support, so check their documentation first. Contributions welcome.

## Inputs
| Variable | How to find it |
|---|---|
| Windows ISO | from Microsoft |
| `<vm>` size | OS disk: 64 GiB is enough without games (games go on their own disk, step 10) |
| CPU/RAM | `nproc`, `free -g`; see step 08 for RAM sizing |

## Steps
1. **Prepare the ISO** with VirtIO drivers (storage/network), e.g. `distrobuilder repack-windows`,
   or attach the `virtio-win` ISO as a second CD during setup.
2. **Create the VM**:
   ```sh
   incus init <vm> --empty --vm -c image.os=Windows -c boot.autostart=false \
     -c limits.cpu=<n> -c limits.memory=<size> -d root,size=64GiB
   incus config device add <vm> vtpm tpm path=/dev/tpm0
   incus config device add <vm> install disk source=/path/windows.iso boot.priority=10
   incus config device add <vm> eth0 nic network=<br>     # or via a network profile
   incus start <vm>
   ```
3. **Install Windows** through the VM's virtual display, viewed from the operator's workstation
   over the network: the Incus web UI console (step 02 item 7), or a remote `incus` client with
   `incus console <vm> --type=vga`. Nothing on the host's own monitor is needed. Then remove the ISO
   device (`incus config device remove <vm> install`).
4. **Incus agent**, as documented by Incus, nothing extra: `incus config device add <vm> agent disk source=agent:config`,
   restart the VM, then in Windows run `install.ps1` from the `incus-agent` CD as Administrator. It
   sets up a boot task that copies the agent from the CD and starts it. Keep the `agent` device: the
   task needs the CD at every boot.
5. **Snapshot** the clean install: `incus snapshot create <vm> clean-install`.

### Required settings
- `boot.autostart=false` for a VM that will own the GPU ([EXP-0034](../experiences/EXP-0034-autostart-unset-restarts-gpu-vm-at-boot.md)).
- Keep the VM's virtual display device; Windows keeps it as a second display (extended mode).
  Don't plan on it as a way in: manage the VM with `incus exec` (agent) or RDP over the network.

## Verify
```sh
incus list <vm>                              # RUNNING
incus exec <vm> -- cmd /c ver                # agent answers (wait 40–60 s after start)
incus exec <vm> -- powershell -NoProfile -Command "Get-CimInstance Win32_OperatingSystem | select Caption,BuildNumber"
```

## Rollback
`incus snapshot restore <vm> clean-install` (read step 12 first), or `incus delete <vm>`.

## Known experiences
- [EXP-0034](../experiences/EXP-0034-autostart-unset-restarts-gpu-vm-at-boot.md): check if `boot.autostart` is unset on a GPU VM
- [EXP-0035](../experiences/EXP-0035-incus-agent-lost-until-fresh-qemu.md): check if `incus exec` says the agent isn't running long after boot
