# FA608PP s2idle GPU resume

## Verified

On one baseline cycle, `PEGP._PS0` saw `DGPS=0` and skipped `PG00._ON`. The GPU’s first PCI power management status read returned `0xffff`.

The [OMPR module](../fixes/fa608pp-ompr/fa608pp_ompr.c) requests `OMPR=3` through NVIDIA’s firmware interface before s2idle. It checks the board, BIOS version, and firmware state before issuing the request. This lets `PEGP._PS3` take the full power-off path and `PEGP._PS0` take the PON path on resume.

The workaround passed 4 of 4 s2idle cycles on the ASUS TUF A16 FA608PP with BIOS 311 and the experimental kernel. The GPU returned through PON in all four cycles, with no Xid errors. The tests included manual and RTC wake. The [AML classifier](../diagnostics/fa608pp-aml/classify.py) identifies the resume path.

## Experimental / hypotheses

The baseline cycle did not identify which component cut GPU power or PCIe access. Stock kernel compatibility, daily suspend integration, and battery drain remain unverified. See [known issues](known-issues.md) for NVMe faults and the first-resume delay.
