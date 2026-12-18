import mmap, os, struct, sys
# read-only: a few i915 display/audio registers of the Arc (BAR0 = GPU MMIO)
fd = os.open("/sys/bus/pci/devices/0000:03:00.0/resource0", os.O_RDONLY | os.O_SYNC)
m = mmap.mmap(fd, 0x100000, mmap.MAP_SHARED, mmap.PROT_READ)
regs = {"DC_STATE_EN": 0x45504, "AUD_FREQ_CNTRL": 0x65900, "AUD_PIN_BUF_CTL": 0x48414,
        "HSW_AUD_CHICKENBIT": 0x65f10, "AUD_PIN_ELD_CP_VLD": 0x650c0, "AUD_CONFIG_A": 0x65000}
for n, o in regs.items():
    print(f"{n:20s} 0x{o:05x} = 0x{struct.unpack_from('<I', m, o)[0]:08x}")
