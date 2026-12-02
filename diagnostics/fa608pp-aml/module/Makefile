# SPDX-License-Identifier: GPL-2.0
obj-m += fa608pp_aml.o
ccflags-y += -I$(src) -I$(srctree)/drivers/acpi/acpica -D_LINUX -DBUILDING_ACPICA
ccflags-$(CONFIG_ACPI_DEBUG) += -DACPI_DEBUG_OUTPUT
