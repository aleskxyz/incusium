# 05 GPU audio (HDMI/DisplayPort)

## Goal
Sound through the monitor in the VM, and on the host again after the VM stops, without reboots.

## Applies when / skip when
- Applies when the monitor's speakers or a receiver on HDMI/DP are used.
- Skip if you use other audio in the VM (USB headset, step 06). If the audio function shares
  the IOMMU group with the GPU, it must still be free for vfio: pass it anyway (simplest) or make
  sure no host driver is bound to it (`echo <gpu-audio> > /sys/bus/pci/devices/<gpu-audio>/driver/unbind`).

## Inputs
| Variable | How to find it |
|---|---|
| `<gpu-audio>` | step 04 |
| Host codec | `grep -l . /proc/asound/card*/codec#* ; grep -h Codec /proc/asound/card*/codec#*` |

## Steps
1. Pass `<gpu-audio>` together with the GPU (step 04, `pci` device).
2. **Test both directions**, in this order, and record the result of each:
   1. host boot → host codec present;
   2. VM start → Windows shows the audio controller **and** a codec child ("HD Audio Driver for
      Display Audio") **and** a monitor endpoint; sound plays;
   3. VM stop → host driver back → host codec present;
   4. VM start again → Windows codec still there.
3. If 2.2 or 2.4 fails: the codec is being lost on reset (bus reset or FLR). If 2.3 fails: the
   guest driver left the display engine in a state the host driver doesn't undo. Check the
   experiences for your device IDs; these are hardware-specific.
4. Never bind the host audio driver to a codec that is in a bad state "to see if it works":
   on Intel Arc a failed host bind also kills the codec for the next VM run
   ([EXP-0005](../experiences/EXP-0005-arc-hdmi-codec-dead-on-host-after-windows.md)).

## Verify
```sh
grep -h Codec /proc/asound/card*/codec#* | grep -i hdmi        # host side, VM stopped
incus exec <vm> -- powershell -NoProfile -Command "Get-PnpDevice -PresentOnly -Class AudioEndpoint,MEDIA | select Status,FriendlyName"
```

## Rollback
Remove the `gpu-audio` device; delete any module/udev rule added for it.

## Known experiences
- [EXP-0002](../experiences/EXP-0002-arc-audio-flr-freezes-host.md): check if resets of the audio function freeze the host (Intel Arc)
- [EXP-0004](../experiences/EXP-0004-arc-hdmi-codec-lost-on-bus-reset.md): check if Windows has the HDA controller but no codec
- [EXP-0005](../experiences/EXP-0005-arc-hdmi-codec-dead-on-host-after-windows.md): check if the host gets "Codec probe error" / "no codecs found" after the VM
