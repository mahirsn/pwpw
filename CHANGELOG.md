# Changelog

This file follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0-alpha] - Unreleased

### Added

- Added [Power Watch](power-watch/power-watch) and its [power-write trace](power-watch/power-watch.bt).
- Added the [OMPR workaround](docs/fa608pp-s2idle-gpu.md), [CPU frequency drop-ins](docs/cpu-frequency-cap.md), and [NVIDIA and PCI diagnostics](docs/nvidia-revoke.md).

### Fixed

- Install both Power Watch systemd units with paths that match the install prefix.
- Stop the CPU frequency diagnostics if the tracer exits before it is ready or fails to become ready within 30 seconds.

### Verified

- The GPU returned through PON without Xid errors in 4 of 4 s2idle cycles on the experimental kernel.
- The CPU cap fix passed 3 of 3 physical AC reconnects. The service start limit changed from five starts per boot to five per five minutes.
- The NVIDIA revoke patch completed cleanup without the target Oops in one traced cycle. PCIe access loss and NVIDIA warnings persisted.
- The [known issues](docs/known-issues.md) include NVMe IOMMU faults on resume and a roughly five-second firmware delay on the first resume after boot.

### Experimental / hypotheses

- The NVIDIA revoke patch remains a candidate.
- Stock kernel compatibility, daily suspend integration, and battery drain remain unverified.
- CPU fix boot ordering, a real crash loop, and a physical AC reconnect that stays in Power Saver beyond 10 seconds remain untested.
