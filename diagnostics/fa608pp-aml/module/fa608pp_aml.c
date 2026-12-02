// SPDX-License-Identifier: GPL-2.0
/* Local diagnostic for the FA608PP.311 OemNv2 SSDT on the E7 kernel. */
#include <linux/dmi.h>
#include <linux/fprobe.h>
#include <linux/module.h>
#include <acpi/acpi.h>
#include "accommon.h"
#include "amlcode.h"

#define CREATE_TRACE_POINTS
#include "aml_trace.h"

static bool named(const struct acpi_namespace_node *node, const char *name)
{
	return node && !memcmp(node->name.ascii, name, 4);
}

static bool gpu_ps0(const struct acpi_namespace_node *node)
{
	static const char path[][5] = { "_PS0", "PEGP", "GPP0", "PCI0", "_SB_" };
	size_t i;

	for (i = 0; i < ARRAY_SIZE(path); i++) {
		if (!named(node, path[i]))
			return false;
		node = node->parent;
	}
	return node && !node->parent;
}

static int record_compare(struct fprobe *fp, unsigned long ip, unsigned long ret_ip,
			  struct ftrace_regs *regs, void *entry_data)
{
	const struct acpi_walk_state *w;
	const struct acpi_namespace_node *node;
	const union acpi_operand_object *lhs, *rhs;
	unsigned long offset;

	if (!trace_aml_compare_enabled())
		return 0;
	w = (void *)ftrace_regs_get_argument(regs, 0);
	if (!w || w->opcode != AML_LOGICAL_EQUAL_OP || !w->op || !w->method_desc)
		return 0;
	node = w->method_node;
	offset = (unsigned long)w->op->common.aml -
		 (unsigned long)w->method_desc->method.aml_start;
	switch (offset) {
	case 0x09: /* _PS0: DGPS == 0 (under LNot) */
		if (w->method_desc->method.aml_length != 0x3e || !gpu_ps0(node))
			return 0;
		break;
	case 0x4d: /* _ON: GSTA() == 0 (under LNot) */
	case 0x7d: /* TDGC == 1 */
	case 0x94: /* DGCX == 3 */
	case 0xc5: /* DGCX == 4 */
		if (w->method_desc->method.aml_length != 0x277 ||
		    !named(node, "_ON_") || !named(node->parent, "PG00") ||
		    !w->next || !gpu_ps0(w->next->method_node) ||
		    node->parent->parent != w->next->method_node->parent->parent)
			return 0;
		break;
	default:
		return 0;
	}

	/* ds_exec_end_op has already resolved both operands for LEqual. */
	lhs = w->operands[0];
	rhs = w->operands[1];
	if (lhs && rhs && lhs->common.type == ACPI_TYPE_INTEGER &&
	    rhs->common.type == ACPI_TYPE_INTEGER)
		trace_aml_compare(offset, lhs->integer.value, rhs->integer.value);
	return 0;
}

static struct fprobe compare_probe = { .entry_handler = record_compare };

static int missed_get(char *buf, const struct kernel_param *kp)
{
	return sysfs_emit(buf, "%lu\n", READ_ONCE(compare_probe.nmissed));
}

static const struct kernel_param_ops missed_ops = { .get = missed_get };
module_param_cb(missed, &missed_ops, NULL, 0444);

static int __init fa608pp_init(void)
{
	static const char *symbols[] = { "acpi_ex_opcode_2A_0T_1R" };

	if (!dmi_match(DMI_BOARD_NAME, "FA608PP") ||
	    !dmi_match(DMI_BIOS_VERSION, "FA608PP.311"))
		return -ENODEV;
	return register_fprobe_syms(&compare_probe, symbols, ARRAY_SIZE(symbols));
}

static void __exit fa608pp_exit(void)
{
	unregister_fprobe(&compare_probe);
}

module_init(fa608pp_init);
module_exit(fa608pp_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Trace resolved ASUS FA608PP BIOS 311 GPU power predicates");
