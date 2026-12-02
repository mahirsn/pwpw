# Import manifest

Source paths are relative to the original `power-watch` tree. The GPL text came from the local SPDX license directory.

Verified marks a file with recorded hardware use, a passing offline check, or a supporting role in one of those checks.
Experimental marks a diagnostic or candidate with limited evidence. The revoke tracepoint ran on hardware and remains a diagnostic.

| Public file | Source path | Status | Purpose |
| --- | --- | --- | --- |
| `power-watch/power-watch` | `power-watch` | Verified | Monitor Linux power state and report rule failures. |
| `power-watch/power-watch.bt` | `power-watch.bt` | Verified | Attribute power-management writes to processes. |
| `power-watch/power-watch.service` | `power-watch.service` | Verified | Run the Power Watch monitor under systemd. |
| `power-watch/power-watch-trace.service` | `power-watch-trace.service` | Verified | Run the power-write trace under systemd. |
| `power-watch/Makefile` | `Makefile` | Verified | Install the monitor, trace, and service units. |
| `fixes/fa608pp-ompr/fa608pp_ompr.c` | `power-warden/diagnostics/fa608pp-ompr/fa608pp_ompr.c` | Verified | Request the firmware power cycle before s2idle on FA608PP with BIOS 311. |
| `fixes/fa608pp-ompr/Makefile` | `power-warden/diagnostics/fa608pp-ompr/Makefile` | Verified | Declare the OMPR module to Kbuild. |
| `diagnostics/fa608pp-aml/run-cycle.sh` | `power-warden/diagnostics/fa608pp-aml/run-cycle.sh` | Verified | Run and record a single guarded AML or OMPR cycle. |
| `diagnostics/fa608pp-aml/filters.txt` | `power-warden/diagnostics/fa608pp-aml/filters.txt` | Verified | Select the 16 events required by the cycle runner. |
| `diagnostics/fa608pp-aml/expected.json` | `power-warden/diagnostics/fa608pp-aml/expected.json` | Verified | Record build checks and hashes for the verified E7 setup. |
| `diagnostics/fa608pp-aml/classify.py` | `power-warden/diagnostics/fa608pp-aml/classify.py` | Verified | Classify the GPU resume path using task-local samples and loss checks. |
| `diagnostics/fa608pp-aml/verify.py` | `power-warden/diagnostics/fa608pp-aml/verify.py` | Verified | Check the AML classifier and optionally verify the probe against local inputs. |
| `diagnostics/fa608pp-aml/module/fa608pp_aml.c` | `power-warden/diagnostics/fa608pp-aml/module/fa608pp_aml.c` | Verified | Supply the firmware comparison probe required by the runner. |
| `diagnostics/fa608pp-aml/module/aml_trace.h` | `power-warden/diagnostics/fa608pp-aml/module/aml_trace.h` | Verified | Declare the comparison trace event used by the probe. |
| `diagnostics/fa608pp-aml/module/Makefile` | `power-warden/diagnostics/fa608pp-aml/module/Makefile` | Verified | Declare probe inputs and flags to Kbuild. |
| `diagnostics/fa608pp-aml/pwtrace-reboot-inhibit.service` | `power-warden/.pwtrace-build/first-boot/pwtrace-reboot-inhibit.service` | Verified | Supply the sleep block that the runner checks and restores. |
| `diagnostics/fa608pp-ompr/replay.py` | `power-warden/reports/ompr3/replay.py` | Verified | Replay six OMPR cases against separately supplied firmware tables. |
| `patches/nvidia/nvidia-revoke-lifetime.patch` | `power-warden/offline-patch-review/nvidia-revoke-lifetime.patch` | Verified | Keep device and display objects alive through revoke cleanup. |
| `patches/linux/amd-pmc-pci-trace.patch` | `power-warden/amd-pmc-pci-trace.patch` | Verified | Record AMD PMC hints and the existing PCI PMCSR read in E6 and E7. |
| `patches/linux/amd-pmc-pci-trace-v2-e7.patch` | `power-warden/E7-review/amd-pmc-pci-trace-v2-e7.patch` | Verified | Extend the E6 patch with the final E7 trace events. |
| `patches/experimental/amd-pmc-pci-trace-v2.patch` | `power-warden/amd-pmc-pci-trace-v2.patch` | Experimental | Preserve the reviewed pre-E7 trace variant as a separate diff. |
| `patches/linux/linux-pci-existing-reads.patch` | `power-warden/offline-patch-review/linux-pci-existing-reads.patch` | Experimental | Sample existing PCI reads while preserving access order and decisions. |
| `patches/experimental/nvidia-vblank-unwind.patch` | `power-warden/offline-patch-review/nvidia-vblank-unwind.patch` | Experimental | Unwind only the vblank entries that setup registered. |
| `patches/experimental/nvidia-revoke-trace.patch` | `power-warden/offline-patch-review/revoke-trace/nvidia-revoke-trace.patch` | Experimental | Measure the revoke entry and exit with a diagnostic tracepoint. |
| `tests/revoke-trace/generate.py` | `power-warden/offline-patch-review/revoke-trace/generate.py` | Experimental | Regenerate the diagnostic diff against the functional NVIDIA candidate. |
| `diagnostics/revoke-trace/check-live-trace.sh` | `power-warden/.nvidia-e7-revoke-trace.c1c9Gf/boot-test/check-live-trace.sh` | Experimental | Check the diagnostic tracepoint in a temporary tracefs instance. |
| `tests/verify.py` | `power-warden/offline-patch-review/verify.py` | Verified | Check exact patch context and run the NVIDIA and PCI models. |
| `tests/BASE-SHA256SUMS` | `power-warden/offline-patch-review/BASE-SHA256SUMS` | Verified | Identify the exact source files that the patch tests expect. |
| `tests/lifetime-fixture.c.in` | `power-warden/offline-patch-review/lifetime-fixture.c.in` | Verified | Exercise revoke lifetime, last-close cleanup, and vblank unwind. |
| `tests/pci-fixture.c.in` | `power-warden/offline-patch-review/pci-fixture.c.in` | Verified | Exercise PCI read, write, target, and trace decisions. |
| `tests/finalizer/check.py` | `power-warden/offline-patch-review/finalizer/check.py` | Verified | Run the NVIDIA finalizer and patched ownership model. |
| `tests/finalizer/fixture.c.in` | `power-warden/offline-patch-review/finalizer/fixture.c.in` | Verified | Supply mocks and cases for the extracted finalizer. |
| `systemd/nvidia-powerd.service.d/wait-for-boost.conf` | `power-warden/CPU-POWER-EVIDENCE/C3/wait-for-boost.conf` | Verified | Wait for boost before nvidia-powerd reads the CPU cap. |
| `systemd/nvidia-powerd.service.d/start-limit.conf` | `power-warden/CPU-POWER-EVIDENCE/C3/start-limit.conf` | Verified | Use a five-minute start limit so separate AC events can recover. |
| `diagnostics/cpu-frequency/nvpd-io.bt` | `power-warden/CPU-POWER-EVIDENCE/C3/nvpd-io.bt` | Verified | Trace nvidia-powerd CPUFreq reads and writes. |
| `diagnostics/cpu-frequency/verify-fix.sh` | `power-warden/CPU-POWER-EVIDENCE/C3/verify-fix.sh` | Verified | Verify timing and profile cases with the drop-in installed. |
| `diagnostics/cpu-frequency/run-c3r.sh` | `power-warden/CPU-POWER-EVIDENCE/C3/run-c3r.sh` | Verified | Reproduce the CPU cap over repeated profile cycles. |
| `diagnostics/cpu-frequency/read-aperf-mperf.c` | `power-warden/CPU-POWER-EVIDENCE/read-aperf-mperf.c` | Verified | Measure effective CPU frequency with APERF and MPERF. |
| `diagnostics/cpu-frequency/cpufreq-write.bt` | `power-warden/CPU-POWER-EVIDENCE/C2/cpufreq-write.bt` | Verified | Trace CPUFreq writes from any process and report syscall results. |
| `patches/nvidia/COPYING` | `power-warden/.pwtrace-e7-build/open-gpu-kernel-modules-620.73.04/COPYING` | Verified | Preserve the upstream NVIDIA license notice for the patches. |
| `LICENSE` | `/usr/share/licenses/spdx/GPL-2.0-only.txt` | Verified | Supply the full GPL version 2 text. |
| `LICENSES.md` | Created for this import | Verified | Map each imported file to its license. |
| `MANIFEST.md` | Created for this import | Verified | Record the allowlist and validation scope. |

## Validation scope

- OMPR restored GPU access with manual and RTC wake on FA608PP with BIOS 311. The first wake after boot can still incur a firmware delay.
- The NVIDIA lifetime patch completed revoke in one traced suspend cycle without the target Oops. PCIe access loss and nine NVIDIA warnings persisted.
- Apply the E6 trace patch before the final E7 extension. The [experimental v2 patch](patches/experimental/amd-pmc-pci-trace-v2.patch) also applies on top of the E6 result as an alternative to the final E7 extension. The duplicate E6 copies and the superseded review revision were excluded.
- The passive PCI patch and the vblank unwind patch passed offline models. The active E8 config-read experiment was canceled.
- The CPUFreq drop-ins passed three physical AC reconnects. A start that stays in Power Saver through the wait timeout can still leave a CPU cap. Boot ordering remains untested.

## Local inputs and paths

- Run `python3 tests/verify.py LINUX NVIDIA` with the E6/E7-patched Linux 7.3.6 tree and unmodified NVIDIA 620.73.04 source. The verifier checks input hashes.
- Run `python3 tests/finalizer/check.py NVIDIA` with the same unmodified NVIDIA source. The revoke trace generator takes NVIDIA source with the lifetime patch applied.
- Run `python3 diagnostics/fa608pp-aml/verify.py` for the synthetic classifier cases. Add `--probe-inputs ACPI_ZIP PROBE_KO E7_BUILD PROBE_OBJECT` for the probe checks.
- Run `python3 diagnostics/fa608pp-ompr/replay.py TABLES` with locally extracted BIOS 311 tables. It uses `bwrap` and `acpiexec`. The verifier and replay inputs are separate from this tree.
- The AML cycle runner expects the E7 diagnostic boot, the sleep-block service, a local Digit session, and a reachable SSH observer.
- Set `PW_RUN_USER` to the local desktop account and `PW_OBSERVER` to the SSH destination. The observer needs the `/mnt/ssd/power-warden-recovery/experiments` directory.
- Set `PW_EXPECTED`, `PW_AML_MODULE`, and `PW_OMPR_MODULE` for a new diagnostic build. The reference JSON contains the build checks for the original E7 setup.
- The AML runner requests suspend and can request poweroff after a critical fault. The CPUFreq lab scripts change power profiles, service state, and CPUFreq caps.
- The obsolete AML recovery adapters, private captures, firmware tables, and build artifacts were excluded.
