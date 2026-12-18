#!/usr/bin/python3 -I
# audchicken.py [read|clear]: Arc A310 HSW_AUD_CHICKENBIT (GPU MMIO 0x65f10).
# Windows leaves bits 14 and 0 set (0xc0004001); fresh boot value is 0xc0000000. "clear" clears
# only bits 14 and 0 (read-modify-write). Docs: vm-guide (guide/04-07, experiences/)
import mmap, os, struct, sys
OFF, MASK = 0x65f10, (1 << 14) | (1 << 0)
fd = os.open("/sys/bus/pci/devices/0000:03:00.0/resource0", os.O_RDWR | os.O_SYNC)
m = mmap.mmap(fd, 0x100000, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE)
v = struct.unpack_from("<I", m, OFF)[0]
print(f"HSW_AUD_CHICKENBIT = 0x{v:08x}")
if len(sys.argv) > 1 and sys.argv[1] == "clear" and v & MASK:
    struct.pack_into("<I", m, OFF, v & ~MASK)
    print(f"HSW_AUD_CHICKENBIT -> 0x{struct.unpack_from('<I', m, OFF)[0]:08x}")
