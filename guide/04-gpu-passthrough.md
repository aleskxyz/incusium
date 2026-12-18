# 04 GPU passthrough

## Goal
The VM owns the display GPU (`<gpu>`, chosen in step 00) while it runs and drives the monitor; the host gets the GPU back
when the VM stops, without host freezes.

## Applies when / skip when
- Applies when the VM should show on a real monitor or needs real 3D performance.
- Skip for headless-only VMs.

## Inputs
| Variable | How to find it |
|---|---|
| `<gpu>`, `<gpu-audio>` | `lspci -nnD | grep -E 'VGA|3D|Display|Audio'` (same slot/bus, functions or neighbouring buses) |
| IOMMU group | `readlink /sys/bus/pci/devices/<gpu>/iommu_group` (step 01) |
| Host users of the GPU | `sudo lsof /dev/dri/* 2>/dev/null`, `systemctl list-units` (display manager, GPU tools) |
| Reset methods | `cat /sys/bus/pci/devices/<gpu>/reset_method /sys/bus/pci/devices/<gpu-audio>/reset_method` |

## Steps
1. **Free the GPU on the host.** Nothing on the host may hold it when the VM starts: no display
   manager or container desktop on it, no tool mapping its registers. If another GPU of the host
   uses the **same driver** (e.g. both `amdgpu`), you can't unload the driver: make sure no display
   server or compositor opens `<gpu>` (`sudo lsof /dev/dri/by-path/pci-<gpu>-*` must be empty);
   Incus then unbinds just that device. If that fails, bind it to `vfio-pci` at boot with
   `driver_override` and accept that the host never uses it. Host services that use it
   must be stopped before the VM starts and started after (the watcher does this, step 07).
2. **Check experiences for your GPU's PCI IDs.** Reset behaviour decides whether the second VM
   start works or freezes the host. Do **not** experiment with manual resets without the operator.
3. **Add the devices** (VM stopped). Put them in the VM's desktop profile (step 08) rather than on
   the instance:
   ```sh
   incus profile create <vm>-desktop
   incus profile device add <vm>-desktop gpu gpu gputype=physical pci=<gpu>
   incus profile device add <vm>-desktop gpu-audio pci address=<gpu-audio>    # step 05
   incus profile add <vm> <vm>-desktop
   ```
   Incus binds the devices to `vfio-pci` at start. All devices of the IOMMU group (except bridges)
   must be free.
4. **First start** with the host driver freshly loaded (after a host boot is the safest first test).
   Watch the VM's virtual display remotely (step 03) and manage Windows with `incus exec`:
   Windows first shows on the virtual display.
5. **Windows driver.**
   - Snapshot first: `incus snapshot create <vm> pre-gpu-driver </dev/null` (VM stopped is safest).
   - Install the GPU vendor's driver by hand, over the remote virtual display (step 03) or RDP; RDP is
     enabled in step 11 but can be turned on now: `prep.ps1 -EnableRDP` only
     ([prep.ps1](../reference/windows/prep.ps1)).
   - Stop Windows Update from replacing it, for this GPU only (`DenyDeviceIDs` policy,
     [EXP-0007](../experiences/EXP-0007-windows-update-replaces-gpu-driver.md)).
   - Make the real monitor the main display; set the display mode (extend or duplicate) to taste.
6. **Stop/start cycle test**: shut down inside Windows → host gets the GPU back (step 07) → start
   again → stop again. Watch `dmesg -w` on the host over SSH.
7. **Restart from inside Windows** and **forced stop** (`incus stop --force`) once each, to know
   they're safe.

## Verify
```sh
lspci -nnk -s <gpu>                       # VM running: vfio-pci; VM stopped: host driver
incus exec <vm> -- powershell -NoProfile -Command "Get-PnpDevice -Class Display | select Status,FriendlyName"
cat /sys/bus/pci/devices/<gpu>/reset_method /sys/bus/pci/devices/<gpu-audio>/reset_method
dmesg | grep -iE 'vfio|reset' | tail
```
Expected: GPU `OK` in Windows with the vendor driver; host driver back after every stop;
two starts in a row without a host reboot and without freezing.

## Rollback
`incus profile remove <vm> <vm>-desktop`; delete udev rules/modules added for resets; the host
driver rebinds after the next stop or reboot.

## Known experiences
- [EXP-0002](../experiences/EXP-0002-arc-audio-flr-freezes-host.md): check if the host freezes on the second VM start (Intel Arc: audio FLR)
- [EXP-0003](../experiences/EXP-0003-arc-gpu-flr-safe-d3-and-rebar-ruled-out.md): check before changing D3/ReBAR settings to fix freezes
- [EXP-0006](../experiences/EXP-0006-gpu-control-daemon-must-stop-before-vfio.md): check if a host tool maps the GPU's registers (fan/power control)
- [EXP-0007](../experiences/EXP-0007-windows-update-replaces-gpu-driver.md): check if Windows Update installs an old GPU driver
- [EXP-0008](../experiences/EXP-0008-gpu-driver-blocked-after-pci-layout-change.md): check if the monitor is black after adding/removing VM devices
- [EXP-0009](../experiences/EXP-0009-incus-restart-vfio-busy.md): check if `incus restart` fails with `/dev/vfio/N` busy
- [EXP-0034](../experiences/EXP-0034-autostart-unset-restarts-gpu-vm-at-boot.md): check if the VM may autostart and grab the GPU at boot
- [EXP-0036](../experiences/EXP-0036-arc-in-vm-looks-wrong-but-is-fine.md): check if the guest shows PCIe x1 or ReBAR off
