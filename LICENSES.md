# File licenses

The repository uses GPL-2.0-only for project files without an SPDX tag. The six upstream NVIDIA files quoted in the patches have individual MIT terms. See [NVIDIA file notices](patches/nvidia/NOTICES.md).

The resulting linked NVIDIA Linux kernel module is dual-licensed under MIT OR GPL-2.0-only. See [NVIDIA COPYING](patches/nvidia/COPYING) for the linked-module terms.

| File | License | Source of license |
| --- | --- | --- |
| `power-watch/power-watch` | GPL-2.0-only | Project default for an untagged file |
| `power-watch/power-watch.bt` | GPL-2.0-only | Project default for an untagged file |
| `power-watch/power-watch.service` | GPL-2.0-only | Project default for an untagged file |
| `power-watch/power-watch-trace.service` | GPL-2.0-only | Project default for an untagged file |
| `power-watch/Makefile` | GPL-2.0-only | SPDX tag |
| `fixes/fa608pp-ompr/fa608pp_ompr.c` | GPL-2.0-only | Existing `GPL-2.0` SPDX tag |
| `fixes/fa608pp-ompr/Makefile` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/fa608pp-aml/run-cycle.sh` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/fa608pp-aml/filters.txt` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/fa608pp-aml/expected.json` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/fa608pp-aml/classify.py` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/fa608pp-aml/verify.py` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/fa608pp-aml/module/fa608pp_aml.c` | GPL-2.0-only | Existing `GPL-2.0` SPDX tag |
| `diagnostics/fa608pp-aml/module/aml_trace.h` | GPL-2.0-only | Existing `GPL-2.0` SPDX tag |
| `diagnostics/fa608pp-aml/module/Makefile` | GPL-2.0-only | Existing `GPL-2.0` SPDX tag |
| `diagnostics/fa608pp-aml/pwtrace-reboot-inhibit.service` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/fa608pp-ompr/replay.py` | GPL-2.0-only | Project default for an untagged file |
| `patches/nvidia/nvidia-revoke-lifetime.patch` | MIT | Upstream file notices in `patches/nvidia/NOTICES.md` |
| `patches/linux/amd-pmc-pci-trace.patch` | GPL-2.0-only | Linux kernel patch license |
| `patches/linux/amd-pmc-pci-trace-v2-e7.patch` | GPL-2.0-only | Linux kernel patch license |
| `patches/experimental/amd-pmc-pci-trace-v2.patch` | GPL-2.0-only | Linux kernel patch license |
| `patches/linux/linux-pci-existing-reads.patch` | GPL-2.0-only | Linux kernel patch license |
| `patches/experimental/nvidia-vblank-unwind.patch` | MIT | Upstream file notices in `patches/nvidia/NOTICES.md` |
| `patches/experimental/nvidia-revoke-trace.patch` | MIT for quoted NVIDIA code. GPL-2.0-only for `nvkms-revoke-trace.h` | Upstream file notices in `patches/nvidia/NOTICES.md` and the new trace header's SPDX tag in the diff |
| `tests/revoke-trace/generate.py` | GPL-2.0-only for the generator and generated trace header | Project default for an untagged file and the SPDX tag in the header template |
| `diagnostics/revoke-trace/check-live-trace.sh` | GPL-2.0-only | Project default for an untagged file |
| `tests/verify.py` | GPL-2.0-only | Project default for an untagged file |
| `tests/BASE-SHA256SUMS` | GPL-2.0-only | Project default for an untagged file |
| `tests/lifetime-fixture.c.in` | GPL-2.0-only | Project default for an untagged file |
| `tests/pci-fixture.c.in` | GPL-2.0-only | Project default for an untagged file |
| `tests/finalizer/check.py` | GPL-2.0-only | Project default for an untagged file |
| `tests/finalizer/fixture.c.in` | GPL-2.0-only | Project default for an untagged file |
| `systemd/nvidia-powerd.service.d/wait-for-boost.conf` | GPL-2.0-only | Project default for an untagged file |
| `systemd/nvidia-powerd.service.d/start-limit.conf` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/cpu-frequency/nvpd-io.bt` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/cpu-frequency/verify-fix.sh` | GPL-2.0-only | SPDX tag |
| `diagnostics/cpu-frequency/run-c3r.sh` | GPL-2.0-only | SPDX tag |
| `diagnostics/cpu-frequency/read-aperf-mperf.c` | GPL-2.0-only | Project default for an untagged file |
| `diagnostics/cpu-frequency/cpufreq-write.bt` | GPL-2.0-only | Project default for an untagged file |
| `patches/nvidia/NOTICES.md` | MIT for each quoted source file | Original file-level notices |
| `patches/nvidia/COPYING` | MIT for individual files | Upstream package notice |
| NVIDIA Linux kernel module | MIT OR GPL-2.0-only | Upstream linked-module terms in `patches/nvidia/COPYING` |
| `LICENSE` | GPL-2.0-only | Local SPDX copy of the full license |
| `LICENSES.md` | GPL-2.0-only | Project default |
| `MANIFEST.md` | GPL-2.0-only | Project default |
