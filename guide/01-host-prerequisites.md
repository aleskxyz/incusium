# 01 Host prerequisites

## Goal
A host whose firmware and kernel allow VFIO passthrough, that doesn't sleep, and runs at full
CPU speed.

## Applies when / skip when
- Always.

## Inputs
| Variable | How to find it |
|---|---|
| CPU vendor | `grep -m1 vendor_id /proc/cpuinfo` (`GenuineIntel` → `intel_iommu`, `AuthenticAMD` → `amd_iommu`) |
| Bootloader | `ls /etc/default/grub /boot/loader/entries 2>/dev/null` |

## Steps
1. **BIOS/UEFI** (operator): enable VT-x/AMD-V and VT-d/AMD-Vi (IOMMU). Enable Resizable BAR /
   Above 4G decoding if the display GPU benefits (Intel Arc does). With several GPUs, the BIOS
   primary display decides where boot messages appear; this guide doesn't depend on it (everything
   runs over SSH). Secure Boot: off if your kernel isn't signed.
2. **Kernel.** A recent kernel helps for new GPUs. Check that IOMMU is on by default:
   ```sh
   grep -E 'CONFIG_(INTEL|AMD)_IOMMU' /boot/config-$(uname -r)
   ```
   Add to the kernel command line (Intel; AMD has IOMMU on by default, `iommu=pt` still useful):
   ```sh
   sudo cp /etc/default/grub /etc/default/grub.before-iommu
   # GRUB_CMDLINE_LINUX_DEFAULT="... intel_iommu=on iommu=pt"
   sudo update-grub && sudo reboot
   ```
3. **Check the IOMMU groups.** The GPU and its audio function should share a group only with
   PCI bridges/switch ports, nothing the host needs. If not, you need a different slot or ACS
   override (not covered).
4. **GPU firmware.** Install the newest firmware package your distribution offers for the GPU
   (Debian: `firmware-intel-graphics`/`firmware-amd-graphics`, from backports if the kernel asks
   for a newer GuC/HuC; Ubuntu/Fedora: `linux-firmware`). Check `dmesg | grep -iE 'guc|huc|dmc'` for "recommended" warnings.
5. **No host sleep.** A host that suspends takes every instance with it, and a broken resume
   reboots everything:
   ```sh
   sudo systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target suspend-then-hibernate.target
   ```
6. **CPU governor** (optional, desktop responsiveness):
   [tmpfiles-cpu-performance.conf](../reference/host/tmpfiles-cpu-performance.conf) →
   `/etc/tmpfiles.d/cpu-performance.conf` (governor `performance`, EPB 0).
7. **Modules containers need** (they can't load modules): e.g. `ntfs3` (only with the games disk, step 10),
   `uhid` (Bluetooth HID in a container), `exfat`, `wireguard`; with Docker in the container its storage and NAT
   modules ([modules-load-docker-ct.conf](../reference/host/modules-load-docker-ct.conf), EXP-0050); with the webcam
   relay `v4l2loopback` (DKMS, EXP-0049). One file per purpose in `/etc/modules-load.d/`.
8. **GPU fan and power control** (optional, Intel Arc A310 only). Linux has no fan curve or power
   limit control for this card. We use `a310ctl` (fan curve, power and temperature limits, overclock),
   a small open-source tool from github.com/aleskxyz/a310ctl. Install the `.deb` from its
   releases page and check it against the release's `SHA256SUMS`:
   ```sh
   curl -fsSLO https://github.com/aleskxyz/a310ctl/releases/download/<version>/a310ctl_<version>_amd64.deb
   curl -fsSLO https://github.com/aleskxyz/a310ctl/releases/download/<version>/SHA256SUMS
   sha256sum -c --ignore-missing SHA256SUMS
   sudo apt-get install ./a310ctl_<version>_amd64.deb     # enables and starts a310ctl.service
   sudoedit /etc/a310ctl/config.yaml; sudo a310ctl check; sudo a310ctl status
   ```
   Not from an apt repository, so updates are manual. If the VM gets this GPU, the service must
   stop before the VM takes it ([EXP-0006](../experiences/EXP-0006-gpu-control-daemon-must-stop-before-vfio.md), step 07).

## Verify
```sh
cat /proc/cmdline                                   # Intel: has intel_iommu=on iommu=pt; AMD: nothing required (iommu=pt optional)
dmesg | grep -iE 'DMAR: IOMMU enabled|AMD-Vi'       # IOMMU enabled
ls /sys/kernel/iommu_groups | wc -l                 # > 0
readlink /sys/bus/pci/devices/<gpu>/iommu_group     # same group as <gpu-audio>
busctl call org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager CanSuspend   # "no"
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
```

## Rollback
`/etc/default/grub.before-iommu` back + `update-grub`; `systemctl unmask` the sleep targets;
delete the tmpfiles and modules-load files.

## Known experiences
- [EXP-0001](../experiences/EXP-0001-zabbly-kernel-iommu-off-by-default.md): check if `iommu_groups` is empty although VT-d is on
- [EXP-0006](../experiences/EXP-0006-gpu-control-daemon-must-stop-before-vfio.md): check if a host tool like `a310ctl` controls the GPU that a VM will take
- [EXP-0047](../experiences/EXP-0047-sleep-in-container-suspends-host.md): check if a host suspend doesn't resume
- [EXP-0049](../experiences/EXP-0049-webcam-1080p-via-on-demand-v4l2loopback-relay.md): check if `v4l2loopback-dkms` doesn't build on your kernel
- [EXP-0050](../experiences/EXP-0050-docker-in-host-network-container-own-netns.md): check which modules Docker in a container needs
