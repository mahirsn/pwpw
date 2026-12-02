// SPDX-License-Identifier: GPL-2.0
/*
 * FA608PP BIOS 311: ask the firmware for its full GPU power-off at the next
 * PEGP._PS3 of an s2idle suspend, so that PEGP._PS0 runs PG00._ON on resume.
 *
 * The request uses the firmware's own interface, NVOP function 0x1A with
 * FLCH=1 and OPCE=3. It does not change GPRF (DVSC=0). It only arms when the
 * firmware would take the full PG00._OFF branch: OMPR=2, DGPS=0, TDGC=0,
 * GSTA=1 and EC VIUF=0. A suspend that ends before _PS3 is disarmed (OPCE=2).
 */
#define pr_fmt(fmt) KBUILD_MODNAME ": " fmt
#include <linux/acpi.h>
#include <linux/dmi.h>
#include <linux/module.h>
#include <linux/suspend.h>

#define GPU "\\_SB.PCI0.GPP0.PEGP"
static const guid_t nvop_guid = GUID_INIT(0xa486d8f8, 0x0bda, 0x471b,
					  0xa7, 0x2b, 0x60, 0x42, 0xa6, 0xb5, 0xbe, 0xe0);
static acpi_handle gpu;
static bool armed;

static int value(const char *path, unsigned long long *out)
{
	return ACPI_FAILURE(acpi_evaluate_integer(NULL, (acpi_string)path, NULL, out)) ? -EIO : 0;
}

static int nvop_opce(u32 opce)
{
	u32 arg = 1 | (opce << 24);	/* FLCH=1, DVSR=0, DVSC=0 */
	union acpi_object buf = { .buffer = { ACPI_TYPE_BUFFER, sizeof(arg), (u8 *)&arg } };
	union acpi_object *ret = acpi_evaluate_dsm(gpu, &nvop_guid, 0x100, 0x1a, &buf);

	if (!ret)
		return -EIO;
	ACPI_FREE(ret);
	return 0;
}

static void report(const char *when)
{
	unsigned long long ompr = ~0ULL, dgps = ~0ULL;

	value(GPU ".OMPR", &ompr);
	value(GPU ".DGPS", &dgps);
	pr_info("%s: OMPR=%llu DGPS=%llu\n", when, ompr, dgps);
}

/* True only when PG00._OFF would take its full POFF branch at the next _PS3. */
static bool full_off_ready(const char *when)
{
	unsigned long long ompr, dgps, tdgc, gsta, viuf, ptof = ~0ULL;

	value("\\PTOF", &ptof);	/* Report only: selects the ALIB/SMU calls in DL23 and L23D. */
	if (value(GPU ".OMPR", &ompr) || value(GPU ".DGPS", &dgps) ||
	    value("\\_SB.PCI0.GPP0.TDGC", &tdgc) || value("\\_SB.PCI0.GPP0.GSTA", &gsta) ||
	    value("\\_SB.PCI0.SBRG.EC0.VIUF", &viuf)) {
		pr_warn("%s: firmware state unreadable\n", when);
		return false;
	}
	pr_info("%s: OMPR=%llu DGPS=%llu TDGC=%llu GSTA=%llu VIUF=%llu PTOF=%lld\n",
		when, ompr, dgps, tdgc, gsta, viuf, (long long)ptof);
	return ompr == 2 && !dgps && !tdgc && gsta == 1 && !viuf;
}

/* PM_POST_SUSPEND reaches this notifier whenever PREPARE returned OK, and also after a later
 * notifier fails PREPARE (notifier_call_chain_robust). After NOTIFY_BAD from here it does not
 * come, so nothing may be armed when this returns NOTIFY_BAD. */
static int notify(struct notifier_block *nb, unsigned long event, void *unused)
{
	unsigned long long ompr;

	if (event == PM_SUSPEND_PREPARE) {
		armed = false;
		/* Loaded only for one experiment: refuse any suspend that would not take the full path. */
		/*
		 * pm_suspend_target_state is still PM_SUSPEND_ON here; the kernel sets it later in
		 * suspend_devices_and_enter(). "mem" follows mem_sleep_current, which is s2idle-only
		 * on this machine; "freeze" is always s2idle.
		 */
		if (!full_off_ready("prepare") || !pm_suspend_default_s2idle()) {
			pr_warn("suspend refused: conditions changed\n");
			return NOTIFY_BAD;
		}
		armed = !nvop_opce(3);
		report(armed ? "armed" : "arm failed");
		if (!armed) {
			nvop_opce(2);	/* in case NVOP wrote OMPR before failing */
			return NOTIFY_BAD;
		}
	} else if (event == PM_POST_SUSPEND && armed) {
		armed = false;
		/* _PS3 resets OMPR to 2. If it is still 3, _PS3 did not run. */
		if (!value(GPU ".OMPR", &ompr) && ompr == 3 && nvop_opce(2))
			pr_err("could not disarm OMPR=3\n");
		report("resumed");
	}
	return NOTIFY_DONE;
}

static struct notifier_block nb = { .notifier_call = notify };

static int __init fa608pp_ompr_init(void)
{
	if (!dmi_match(DMI_BOARD_NAME, "FA608PP") ||
	    !dmi_match(DMI_BIOS_VERSION, "FA608PP.311") ||
	    ACPI_FAILURE(acpi_get_handle(NULL, GPU, &gpu)) ||
	    !acpi_check_dsm(gpu, &nvop_guid, 0x100, BIT(0x1a)))
		return -ENODEV;
	full_off_ready("init");
	return register_pm_notifier(&nb);
}

static void __exit fa608pp_ompr_exit(void)
{
	unregister_pm_notifier(&nb);
}

module_init(fa608pp_ompr_init);
module_exit(fa608pp_ompr_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("FA608PP BIOS 311: firmware GPU power-off for s2idle");
