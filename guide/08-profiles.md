# 08 Desktop and headless profiles

## Goal
Switch each instance between "on the monitor with the hardware" and "in the background without
it", and know which combinations are safe.

## Applies when / skip when
- Applies whenever the VM should run both with and without its hardware; the container rows
  only if step 09 is used. With a VM only, create the two VM profiles and skip the start-order table.

## Inputs
| Variable | How to find it |
|---|---|
| Host RAM | `free -g` |
| Other instances | `incus list` (routers etc. that always run) |

## Steps
1. **Move hardware devices off the instances into profiles** (instances stopped). Instance-level
   keeps only what every mode needs (root disk, NIC, TPM, agent, CPU, `raw.*`).

   | Profile | Contents (ours) |
   |---|---|
   | `<vm>-desktop` | gpu, gpu-audio, USB devices, games disk (if step 10); `limits.memory` |
   | `<vm>-headless` | `limits.memory` only |
   | `<ct>-desktop` | display GPU card + render node, `tty0`, `tty2–5`, `/dev/games` (optional); `limits.memory` |
   | `<ct>-headless` | `limits.memory` only (instance may keep another GPU's render node) |

   Examples: [VM desktop](../reference/host/profile-win11-desktop.yaml),
   [VM headless](../reference/host/profile-win11-headless.yaml),
   [CT desktop](../reference/container/profile-fedora-desktop.yaml),
   [CT headless](../reference/container/profile-fedora-headless.yaml).
   The example sizes are for a 62 GiB host; size yours with item 3.
   Save each instance's config before moving things (`incus config show <name> > before-profiles.yaml`).
2. **Switch** only while the instance is stopped:
   ```sh
   incus profile remove <vm> <vm>-headless && incus profile add <vm> <vm>-desktop
   # or set the whole list; profiles are separate arguments (a comma list is read as one name):
   incus profile assign <vm> default <vm>-desktop
   ```
   Optional helper [incusium](../reference/host/incusium) (bash, calls only `incus`; install to `/usr/local/bin/incusium`).
   It needs the profiles to be named `<name>-<mode>`:
   ```sh
   incusium                 # all instances: state and mode
   incusium <name>          # state, mode, available modes
   incusium <name> <mode>   # swap the <name>-* profile for <name>-<mode> (keeps the others) and start;
                            # refused if running in another mode, nothing if already in that mode
   incusium <name> stop     # incus stop --timeout 120, then --force
   ```
   It doesn't check the start orders of item 4.
3. **RAM**: VM cap + container cap + other instances + host (2–4 GiB) ≤ host RAM for every
   combination that can run together. A container's desktop-only cap can be large, since it never
   runs next to the desktop VM.
4. **Safe orders** (display GPU and games disk have one user at a time):

   | Running | Then start | Safe? |
   |---|---|---|
   | nothing | anything | yes |
   | VM desktop | CT headless | yes |
   | VM desktop | CT desktop | refused by Incus (its required GPU card node is missing) |
   | CT headless | VM desktop | yes |
   | CT desktop | VM headless | yes |
   | VM headless | CT desktop | yes |
   | **CT desktop** | **VM desktop** | **NO**: GPU pulled from under the desktop, NTFS mounted twice → corruption. Nothing stops it; add a guard only if the operator wants one |

5. **Test every safe combination** in both orders; after each, check the host has everything back.

## Verify
```sh
incus list -c nsP
incus config show <vm> --expanded | grep -A3 'gpu:'
```

## Rollback
Re-apply the saved instance configs (`incus config edit <name> < before-profiles.yaml`).

## Known experiences
- [EXP-0017](../experiences/EXP-0017-watcher-stale-device-list-after-profile-switch.md): check if a headless instance still takes hardware after a switch
- [EXP-0031](../experiences/EXP-0031-memory-limits-oom-kills-the-vm.md): check when sizing RAM caps for instances that run together
