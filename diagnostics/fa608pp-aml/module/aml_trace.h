/* SPDX-License-Identifier: GPL-2.0 */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM fa608pp

#if !defined(_TRACE_FA608PP_AML_H) || defined(TRACE_HEADER_MULTI_READ)
#define _TRACE_FA608PP_AML_H
#include <linux/tracepoint.h>

/* Offsets are relative to the first AML instruction of _PS0 or _ON. */
TRACE_EVENT(aml_compare,
	TP_PROTO(u32 offset, u64 lhs, u64 rhs),
	TP_ARGS(offset, lhs, rhs),
	TP_STRUCT__entry(
		__field(u32, offset)
		__field(u64, lhs)
		__field(u64, rhs)
	),
	TP_fast_assign(
		__entry->offset = offset;
		__entry->lhs = lhs;
		__entry->rhs = rhs;
	),
	TP_printk("offset=0x%x lhs=0x%llx rhs=0x%llx",
		  __entry->offset, __entry->lhs, __entry->rhs)
);
#endif

#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE aml_trace
#include <trace/define_trace.h>
