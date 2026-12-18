// SPDX-License-Identifier: GPL-2.0
/*
 * arc_nobusreset: mark PCI devices as "no bus reset" (PCI_DEV_FLAGS_NO_BUS_RESET).
 *
 * Intel Arc A310 passthrough to an Incus VM (win11): FLR of the HDMI audio function
 * (0000:04:00.0) after a Windows session freezes the host, and the bus reset QEMU falls back
 * to wipes the HDMI codec. With reset_method empty AND this flag, the kernel refuses both,
 * vfio's reset fails harmlessly and QEMU starts the VM without resetting the device.
 * Docs: vm-guide (guide/04-07, experiences/)
 */
#include <linux/module.h>
#include <linux/pci.h>

static char *devices = "0000:04:00.0";
module_param(devices, charp, 0444);
MODULE_PARM_DESC(devices, "Comma-separated PCI addresses (DDDD:BB:DD.F) to mark no-bus-reset");

#define MAX_DEVS 8
static struct pci_dev *marked[MAX_DEVS];
static int nmarked;

static int __init arc_nobusreset_init(void)
{
	char *buf, *p, *tok;
	unsigned int dom, bus, slot, fn;

	buf = kstrdup(devices, GFP_KERNEL);
	if (!buf)
		return -ENOMEM;
	p = buf;
	while ((tok = strsep(&p, ",")) && nmarked < MAX_DEVS) {
		struct pci_dev *pdev;

		if (sscanf(tok, "%x:%x:%x.%x", &dom, &bus, &slot, &fn) != 4) {
			pr_warn("arc_nobusreset: bad address '%s'\n", tok);
			continue;
		}
		pdev = pci_get_domain_bus_and_slot(dom, bus, PCI_DEVFN(slot, fn));
		if (!pdev) {
			pr_warn("arc_nobusreset: %s not found\n", tok);
			continue;
		}
		pdev->dev_flags |= PCI_DEV_FLAGS_NO_BUS_RESET;
		marked[nmarked++] = pdev;	/* keep the reference until unload */
		pci_info(pdev, "arc_nobusreset: bus reset disabled\n");
	}
	kfree(buf);
	return nmarked ? 0 : -ENODEV;
}

static void __exit arc_nobusreset_exit(void)
{
	while (nmarked--) {
		marked[nmarked]->dev_flags &= ~PCI_DEV_FLAGS_NO_BUS_RESET;
		pci_info(marked[nmarked], "arc_nobusreset: bus reset allowed again\n");
		pci_dev_put(marked[nmarked]);
	}
}

module_init(arc_nobusreset_init);
module_exit(arc_nobusreset_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Mark PCI devices as no-bus-reset (Arc A310 HDMI audio passthrough)");
