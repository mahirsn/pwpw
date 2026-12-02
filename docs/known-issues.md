# Known issues

## Verified

- NVMe IOMMU `IO_PAGE_FAULT` errors still occurred on resume with [OMPR](fa608pp-s2idle-gpu.md). The RTC tests with these faults reported no filesystem errors.
- The first resume after boot had a roughly five-second firmware delay. Tracing located the delay at the APM SMI in the NVMe `P0NV._ON` method. The delay also occurred without OMPR.
- The [NVIDIA revoke patch](nvidia-revoke.md) completed cleanup without the target Oops in one traced cycle. GPU PCIe access loss and nine NVIDIA warnings remained.
- A manual `nvidia-powerd` start in Power Saver can outlast the wait limit and leave the low [CPU frequency cap](cpu-frequency-cap.md) in place after boost returns.

## Experimental / hypotheses

- The cause of the NVMe IOMMU faults remains open. The first-resume firmware delay has no tested fix.
- OMPR stock kernel compatibility, daily suspend integration, and battery drain remain unverified.
- CPU fix boot ordering, a real crash loop with the new start limit, and a physical AC reconnect in Power Saver beyond 10 seconds remain untested.
