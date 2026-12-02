"""Generate the independent NVIDIA trace diff against the built candidate sources."""
import argparse
from difflib import unified_diff
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("nvidia", type=Path, help="NVIDIA 620.73.04 source with the revoke lifetime patch applied")
base = parser.parse_args().nvidia

def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

files = {}
header = "nvidia-modeset-os-interface.h"
declarations = """void nvkms_close_gpu(NvU32 gpuId, NvBool reset_aware);
NvU64 nvkms_revoke_trace_begin(NvU32 gpuId, NvBool hasDevice);
void nvkms_revoke_trace_end(NvU64 cookie, NvU32 gpuId, NvBool hasDevice);"""
for directory in ("src/nvidia-modeset/os-interface/include", "kernel-open/nvidia-modeset"):
    path = f"{directory}/{header}"
    before = (base / path).read_text()
    files[path] = (before, replace_once(before, declarations.splitlines()[0], declarations))
assert list(files.values())[0] == list(files.values())[1]

path = "src/nvidia-modeset/src/nvkms.c"
before = (base / path).read_text()
entry = """void nvRevokeDevice(NVDevEvoPtr pDevEvo)
{
    const NvBool hasDevice = pDevEvo != NULL;
    const NvU32 gpuId = hasDevice ? pDevEvo->openedGpuIds[0] :
                                  NV0000_CTRL_GPU_INVALID_ID;
    const NvU64 traceCookie = nvkms_revoke_trace_begin(gpuId, hasDevice);

    if (pDevEvo == NULL) {
        if (traceCookie != 0) {
            nvkms_revoke_trace_end(traceCookie, gpuId, hasDevice);
        }
        return;
    }"""
after = replace_once(before, "void nvRevokeDevice(NVDevEvoPtr pDevEvo)\n{\n    if (pDevEvo == NULL) {\n        return;\n    }", entry)
old_end = """    nvFreeDevEvo(pDevEvo);
}

/*!
 * Open callback."""
new_end = """    nvFreeDevEvo(pDevEvo);

    if (traceCookie != 0) {
        nvkms_revoke_trace_end(traceCookie, gpuId, hasDevice);
    }
}

/*!
 * Open callback."""
after = replace_once(after, old_end, new_end)
files[path] = (before, after)

path = "kernel-open/nvidia-modeset/nvidia-modeset-linux.c"
before = (base / path).read_text()
after = replace_once(before, "#include <linux/cdev.h>", "#include <linux/cdev.h>\n#include <linux/atomic.h>")
after = replace_once(after, '#include "nv-chardev-numbers.h"', '''#include "nv-chardev-numbers.h"

#define CREATE_TRACE_POINTS
#include "nvkms-revoke-trace.h"
#undef CREATE_TRACE_POINTS''')
point = "NvBool nvkms_open_gpu(NvU32 gpuId, NvBool reset_aware)"
after = replace_once(after, point, """static atomic64_t nvkms_revoke_sequence = ATOMIC64_INIT(0);

NvU64 nvkms_revoke_trace_begin(NvU32 gpuId, NvBool hasDevice)
{
    NvU64 cookie;

    if (!trace_nvkms_revoke_enabled()) {
        return 0;
    }

    /* Zero is reserved for calls without a trace cookie. */
    do {
        cookie = (NvU64)atomic64_inc_return(&nvkms_revoke_sequence);
    } while (cookie == 0);

    trace_nvkms_revoke(cookie, gpuId, hasDevice, true);
    return cookie;
}

void nvkms_revoke_trace_end(NvU64 cookie, NvU32 gpuId, NvBool hasDevice)
{
    trace_nvkms_revoke(cookie, gpuId, hasDevice, false);
}

""" + point)
files[path] = (before, after)

path = "kernel-open/nvidia-modeset/nvkms-revoke-trace.h"
assert not (base / path).exists()
files[path] = (None, """/* SPDX-License-Identifier: GPL-2.0-only */

#undef TRACE_SYSTEM
#define TRACE_SYSTEM nvidia_modeset

#if !defined(_NVKMS_REVOKE_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define _NVKMS_REVOKE_TRACE_H

#include <linux/tracepoint.h>

TRACE_EVENT(nvkms_revoke,

    TP_PROTO(u64 cookie, u32 gpu_id, bool has_device, bool enter),

    TP_ARGS(cookie, gpu_id, has_device, enter),

    TP_STRUCT__entry(
        __field(u64, cookie)
        __field(u32, gpu_id)
        __field(bool, has_device)
        __field(bool, enter)
    ),

    TP_fast_assign(
        __entry->cookie = cookie;
        __entry->gpu_id = gpu_id;
        __entry->has_device = has_device;
        __entry->enter = enter;
    ),

    TP_printk("cookie=%llu gpu_id=%#x has_device=%d phase=%s",
              (unsigned long long)__entry->cookie, __entry->gpu_id,
              __entry->has_device, __entry->enter ? "enter" : "exit")
);

#endif

#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE nvkms-revoke-trace
#include <trace/define_trace.h>
""")

for path, (before, after) in files.items():
    sys.stdout.write(f"diff --git a/{path} b/{path}\n")
    if before is None:
        sys.stdout.write("new file mode 100644\n")
    sys.stdout.writelines(unified_diff((before or "").splitlines(True), after.splitlines(True),
                                      "/dev/null" if before is None else f"a/{path}", f"b/{path}"))
