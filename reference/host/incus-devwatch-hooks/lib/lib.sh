# Helpers for incus-devwatch hooks:  . /usr/local/lib/incus-devwatch/lib.sh
PCI=/sys/bus/pci/devices
STATE=/run/incus-devwatch

log() { echo "$*"; }

# has_pci ADDR / has_usb VID:PID: is the device in this instance's config (INCUS_PCI / INCUS_USB)?
has_pci() { case " ${INCUS_PCI:-} " in *" $1 "*) return 0;; esac; return 1; }
has_usb() { case " ${INCUS_USB:-} " in *" $1 "*) return 0;; esac; return 1; }
is_vm()   { [ "${INCUS_TYPE:-}" = virtual-machine ]; }

# is_open PATH...: does any process have one of these files open?
is_open() {
  local p f
  for p in "$@"; do
    [ -n "$p" ] || continue
    for f in /proc/[0-9]*/fd/*; do
      [ "$(readlink "$f" 2>/dev/null)" = "$p" ] && return 0
    done
  done
  return 1
}

pci_driver() { local l="$PCI/$1/driver"; [ -L "$l" ] && basename "$(readlink "$l")"; }

# pci_nodes ADDR: the VFIO nodes QEMU holds for a PCI device
pci_nodes() {
  local g; g=$(readlink -f "$PCI/$1/iommu_group" 2>/dev/null) && echo "/dev/vfio/${g##*/}"
  local v; for v in "$PCI/$1"/vfio-dev/vfio*; do [ -e "$v" ] && echo "/dev/vfio/devices/${v##*/}"; done
}
pci_busy() { is_open $(pci_nodes "$1"); }

# pci_reprobe ADDR: let the kernel bind the device's normal host driver
pci_reprobe() {
  local a=$1
  echo > "$PCI/$a/driver_override" 2>/dev/null
  [ -n "$(pci_driver "$a")" ] && echo "$a" > "$PCI/$a/driver/unbind" 2>/dev/null
  echo "$a" > /sys/bus/pci/drivers_probe 2>/dev/null
  log "$a: driver now '$(pci_driver "$a" || true)'"
}
pci_on_host() { local d; d=$(pci_driver "$1"); [ -n "$d" ] && [ "$d" != vfio-pci ]; }

# wait_until SECONDS CMD...: retry CMD every 2 s until it succeeds; fails after SECONDS
wait_until() {
  local end=$(( $(date +%s) + $1 )); shift
  until "$@"; do [ "$(date +%s)" -ge "$end" ] && return 1; sleep 2; done
}

# USB: usb_dev VID:PID -> sysfs dir of the present device (first match); usb_node DIR -> /dev/bus/usb/BBB/DDD
usb_dev() {
  local d v=${1%%:*} p=${1#*:}
  for d in /sys/bus/usb/devices/[0-9]*-*; do
    case ${d##*/} in *:*) continue;; esac
    [ "$(cat "$d/idVendor" 2>/dev/null)" = "$v" ] || continue
    [ -z "$p" ] || [ "$(cat "$d/idProduct" 2>/dev/null)" = "$p" ] || continue
    echo "$d"; return 0
  done
  return 1
}
usb_node() { printf '/dev/bus/usb/%03d/%03d\n' "$(cat "$1/busnum")" "$(cat "$1/devnum")"; }
usb_busy() { local d; d=$(usb_dev "$1") && is_open "$(usb_node "$d")"; }
usb_has_driver() { ls -d "$1":*/driver >/dev/null 2>&1; }

# inst_stopped: is $INCUS_INSTANCE stopped right now (not started again meanwhile)?
inst_stopped() { incus query "/1.0/instances/$INCUS_INSTANCE/state" 2>/dev/null | grep -q '"status": "Stopped"'; }
