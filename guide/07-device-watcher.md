# 07 Device watcher (event hooks)

## Goal
React to Incus instance events with small scripts: give devices back to the host when their
user is gone, and prepare devices before an instance takes them. The watcher itself only turns
events into hook calls; everything device-specific lives in hooks.

## Applies when / skip when
- Applies as soon as a device moves between host and an instance (steps 04–06, 10).

## Inputs
| Variable | How to find it |
|---|---|
| Devices per instance | `incus config show <name> --expanded` |
| What each device needs | the experiences of steps 04–06 and 10 |

## How it works
Core: [incus-devwatch](../reference/host/incus-devwatch) (Python, standard library, ~215 lines),
unit [incus-devwatch.service](../reference/host/incus-devwatch.service).

| Hook point | Fired on | Typical use |
|---|---|---|
| `starting` | Incus operation "Starting instance", before Incus detaches any device | stop host services using a device, release a device from its host driver, remember USB ports |
| `started` | lifecycle `instance-started` | re-attach devices that re-enumerated during the start |
| `stopped` | `instance-stopped`, `instance-shutdown`, a failed start; and once per stopped instance when the watcher starts (`INCUS_REASON=startup`, i.e. at host boot) | give devices back to host drivers, restart host services |
| `periodic` | no instance; each hook on its own interval, set by a line `# period: <n>[s\|m\|h]` in the script (default 5m, `0` = never); checked every 10 s, skipped while a start is in progress, a hook never overlaps itself | keep things in place (e.g. a volume mapping) |

Hooks are the executables in `/etc/incus-devwatch/<point>.d/`, run in name order. One instance's
events run one at a time in their own thread; other instances aren't blocked. Every output line is
logged as `[<point> <instance>] <hook>: …`; a failing hook is logged and the next one runs.

Environment for hooks: `INCUS_EVENT`, `INCUS_REASON`, `INCUS_INSTANCE`, `INCUS_TYPE`
(`container`/`virtual-machine`), `INCUS_PCI` (PCI addresses of its `gpu`/`pci` devices),
`INCUS_USB` (`vid:pid` of its `usb` devices), `INCUS_DEVICES` (JSON file of its expanded devices),
`INCUS_PROFILES`. The device lists are read from the instance's config at event time, so profile
switches are always seen ([EXP-0017](../experiences/EXP-0017-watcher-stale-device-list-after-profile-switch.md)).

Helpers for hooks: [lib.sh](../reference/host/incus-devwatch-hooks/lib/lib.sh)
(`has_pci`, `has_usb`, `is_vm`, `pci_busy`, `pci_reprobe`, `pci_on_host`, `usb_dev`, `usb_busy`,
`usb_has_driver`, `wait_until`, `inst_stopped`, `log`) and
[mmio-clear](../reference/host/incus-devwatch-hooks/lib/mmio-clear).

### Rules for hooks
- Act only on devices of the instance in `INCUS_INSTANCE` (`has_pci` / `has_usb`), and exit 0 when
  the hook doesn't apply.
- Before giving a device back, wait until no process holds it (`pci_busy` / `usb_busy`) and check
  the instance is still stopped (`inst_stopped`), so a quick restart isn't disturbed.
- Be idempotent: `stopped` hooks also run at host boot and may run twice for one stop.
- Keep each hook to one job; order with the number prefix.

## Hooks
Generic (useful on most machines), in [reference/host/incus-devwatch-hooks](../reference/host/incus-devwatch-hooks/):

| Hook | Does |
|---|---|
| `starting.d/10-remember-usb-ports` | VMs: note the hub port of each USB device |
| `started.d/50-usb-port-cycle` | VMs, at +3 s and +15 s: cycle the port of USB devices that didn't arrive ([EXP-0013](../experiences/EXP-0013-usb-device-reenumerates-during-vm-start.md)) |
| `stopped.d/20-pci-giveback` | PCI devices left on `vfio-pci`: rebind the host driver, retry 90 s ([EXP-0010](../experiences/EXP-0010-forced-stop-drivers-probe-einval.md)) |
| `stopped.d/40-usb-reenumerate` | USB devices left without a driver ([EXP-0011](../experiences/EXP-0011-usb-devices-without-driver-after-vm-stop.md)) |

Examples from our machine (copy and adapt only if the experiences match yours):

| Hook | Does |
|---|---|
| `starting.d/20-a310ctl-stop`, `stopped.d/50-a310ctl-start` | GPU control daemon off while the VM has the GPU ([EXP-0006](../experiences/EXP-0006-gpu-control-daemon-must-stop-before-vfio.md)) |
| `starting.d/30-bluetooth-to-vm`, `stopped.d/30-bluetooth-to-host` | Intel AX200 Bluetooth handover ([EXP-0012](../experiences/EXP-0012-intel-ax200-bluetooth-shared-host-and-vm.md)) |
| `stopped.d/10-arc-giveback` | Intel Arc: register fix, GPU before audio, codec check ([EXP-0005](../experiences/EXP-0005-arc-hdmi-codec-dead-on-host-after-windows.md)) |
| `stopped.d/60-games-volume`, `periodic.d/60-games-volume` | only with the games disk (step 10): keep the games LV active and its partition mapped ([EXP-0019](../experiences/EXP-0019-lvm-thin-lv-deactivated-after-vm-stop.md), LVM only) |

## Steps
1. Install the core to `/usr/local/sbin/incus-devwatch`, the helpers to
   `/usr/local/lib/incus-devwatch/`, the unit to `/etc/systemd/system/`. Hooks that call other tools expect
   them in `/usr/local/sbin/` (e.g. [ibt-bootloader](../reference/host/ibt-bootloader), mode 0755, for the
   Bluetooth hooks) and their udev rules in `/etc/udev/rules.d/`
   ([79-incus-devwatch-btusb.rules](../reference/host/79-incus-devwatch-btusb.rules)); then
   `sudo udevadm control --reload`.
2. Create `/etc/incus-devwatch/{starting,started,stopped,periodic}.d/` (root, 0755) and copy the
   generic hooks plus those examples that match your machine. Fix device addresses and names in them.
3. `systemctl daemon-reload && systemctl enable --now incus-devwatch`.
4. Test every instance and profile combination (step 08): start, restart inside the guest,
   normal stop, forced stop, a refused start; after each, check the host has every device back
   with its driver and its services running.

## Verify
```sh
systemctl is-active incus-devwatch
journalctl -u incus-devwatch -n 50 -o cat          # [stopped <vm>] instance-shutdown: N hooks, then hook output
lspci -nnk -s <gpu> | grep 'in use'                 # host driver after VM stop
```

## Rollback
`systemctl disable --now incus-devwatch`; devices then stay on vfio-pci after stops until a reboot.
To disable one hook: `chmod -x` it.

## Known experiences
- [EXP-0006](../experiences/EXP-0006-gpu-control-daemon-must-stop-before-vfio.md): check if a host service must stop before the VM takes a device
- [EXP-0005](../experiences/EXP-0005-arc-hdmi-codec-dead-on-host-after-windows.md): check if a register must be fixed before the host driver binds (Intel Arc audio)
- [EXP-0010](../experiences/EXP-0010-forced-stop-drivers-probe-einval.md): check if `drivers_probe` fails with EINVAL after a stop
- [EXP-0011](../experiences/EXP-0011-usb-devices-without-driver-after-vm-stop.md): check if USB devices return without driver
- [EXP-0012](../experiences/EXP-0012-intel-ax200-bluetooth-shared-host-and-vm.md): check if a Bluetooth chip needs hooks
- [EXP-0013](../experiences/EXP-0013-usb-device-reenumerates-during-vm-start.md): check if a device drops off during the VM start
- [EXP-0017](../experiences/EXP-0017-watcher-stale-device-list-after-profile-switch.md): check if you switch profiles (stale device list)
- [EXP-0019](../experiences/EXP-0019-lvm-thin-lv-deactivated-after-vm-stop.md): check if a VM's block volume is also used outside Incus
