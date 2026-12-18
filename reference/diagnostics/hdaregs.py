import mmap, os, struct, sys
# read-only dump of HDA controller registers (BAR0) of a device with no driver bound
path = f"/sys/bus/pci/devices/{sys.argv[1]}/resource0"
fd = os.open(path, os.O_RDONLY | os.O_SYNC)
m = mmap.mmap(fd, 0x1000, mmap.MAP_SHARED, mmap.PROT_READ)
r16 = lambda o: struct.unpack_from("<H", m, o)[0]
r32 = lambda o: struct.unpack_from("<I", m, o)[0]
print(f"GCAP=0x{r16(0x00):04x} VMIN/VMAJ={m[2]}/{m[3]} GCTL=0x{r32(0x08):08x} (CRST={r32(0x08)&1}) "
      f"WAKEEN=0x{r16(0x0c):04x} STATESTS=0x{r16(0x0e):04x} INTCTL=0x{r32(0x20):08x} "
      f"CORBCTL=0x{m[0x4c]:02x} RIRBCTL=0x{m[0x5c]:02x} ICS=0x{r16(0x68):04x}")
