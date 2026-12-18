# 06 USB devices and Bluetooth

## Goal
Keyboard, mouse, webcam, headset and Bluetooth belong to the VM while it runs and return to
the host afterwards.

## Applies when / skip when
- Applies for the desktop profile of the VM.

## Inputs
| Variable | How to find it |
|---|---|
| `<usb:vvvv:pppp>` | `lsusb`; for input receivers `ls -l /dev/input/by-id/` and test which one carries the keyboard |
| Speed | `lsusb -t` (480M = high speed; matters for webcams) |
| Bluetooth chip | `lsusb` (e.g. Intel `8087:xxxx`), `hciconfig`/`btmgmt info` |

## Steps
1. **Decide what stays on the host.** While the VM runs, passed devices are gone from the host.
   The way in is SSH from another machine (step 00); test it before the first VM start. Don't count
   on a spare keyboard or another screen on the host.
2. **Add devices by vendor:product** to the desktop profile (they are optional: the VM starts
   without them and they hot-plug when plugged in):
   ```sh
   incus profile device add <vm>-desktop <name> usb vendorid=<vvvv> productid=<pppp>
   ```
   Use `busnum`/`devnum` only if two identical devices must go to different places.
3. **Enough USB2 ports.** Incus' xHCI has 8 USB2 ports and the console's SPICE redirection takes 3.
   With more than ~5 devices, raise it (VM stopped):
   ```sh
   incus config set <vm> raw.qemu.conf='[device "qemu_usb"]
   p2 = "15"'
   ```
4. **Bluetooth shared between host and VM.** The host driver must let go before the VM starts and
   take the chip back afterwards; some chips need a firmware reset in between so the guest can load
   its own firmware. Handled by `starting`/`stopped` hooks of the watcher (step 07).
   Pairings are per OS.
5. **Test**: cold start, restart inside Windows, stop. After each: devices in Windows (Device
   Manager OK), devices back on the host with drivers.

## Verify
```sh
lsusb                                          # devices present on the bus
for d in /sys/bus/usb/devices/*:1.0; do echo "$d $(basename $(readlink $d/driver 2>/dev/null) 2>/dev/null)"; done   # host drivers after stop
incus exec <vm> -- powershell -NoProfile -Command "Get-PnpDevice -PresentOnly | ? InstanceId -match 'VID_<VVVV>' | select Status,FriendlyName"
incus info <vm> --show-log | grep -i 'speed mismatch'   # must be empty
```

## Rollback
`incus profile device remove <vm>-desktop <name>`; `incus config unset <vm> raw.qemu.conf`.

## Known experiences
- [EXP-0011](../experiences/EXP-0011-usb-devices-without-driver-after-vm-stop.md): check if passed devices have no host driver after a VM stop
- [EXP-0012](../experiences/EXP-0012-intel-ax200-bluetooth-shared-host-and-vm.md): check if you pass an Intel Bluetooth chip (Code 10 in Windows, host re-grabs it)
- [EXP-0013](../experiences/EXP-0013-usb-device-reenumerates-during-vm-start.md): check if a device is on the host bus but never reaches the VM
- [EXP-0014](../experiences/EXP-0014-usb2-port-exhaustion-speed-mismatch.md): check if the start fails with `/dev/fdset` / "speed mismatch"
