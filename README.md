# pwpw

I started pwpw to find out why my laptop lost its GPU after suspend and why its CPU sometimes stayed at 2.4 GHz. The repository includes [Power Watch](power-watch/power-watch), my Linux power monitor, and the patches and diagnostics I used to investigate.

I used Claude and Codex to help with the investigation and code. I reviewed the work and tested it on my laptop, an ASUS TUF A16 FA608PP with BIOS 311 and Arch Linux. It has a Ryzen 9 8940HX and an NVIDIA RTX 5070 Laptop GPU.

## Verified

- My [OMPR workaround](docs/fa608pp-s2idle-gpu.md) passed 4 of 4 s2idle cycles on my experimental kernel. The GPU came back through the firmware’s PON path in all four cycles. I saw no NVIDIA Xid errors in those cycles.
- I traced the [CPU frequency cap](docs/cpu-frequency-cap.md) to `nvidia-powerd`. At startup with boost off, it copies `scaling_max_freq` into the user cap. All three physical AC unplug and reconnect tests passed with the drop-ins. The start limit kept its burst of five and changed its interval from infinity to five minutes.
- The [NVIDIA revoke patch](docs/nvidia-revoke.md) completed cleanup without the target Oops in one traced hardware cycle. PCIe access loss and NVIDIA warnings persisted.
- I still saw NVMe IOMMU `IO_PAGE_FAULT` errors on resume. I traced the roughly five-second delay on the first resume after boot to an APM SMI in the NVMe `P0NV._ON` method. See [known issues](docs/known-issues.md).
- I reproduced the Power Saver timeout with a manual start of `nvidia-powerd`.

## Experimental / hypotheses

Version 0.1.0-alpha is experimental. I tested OMPR only on my experimental kernel. Stock kernel compatibility, daily suspend integration, and battery drain remain unverified.

I have yet to test the CPU fix’s boot ordering or run a real `nvidia-powerd` crash loop with the new start limit. I have yet to test a physical AC reconnect that stays in Power Saver for more than 10 seconds.

The lifetime patch is still a candidate. The [NVIDIA revoke notes](docs/nvidia-revoke.md) list the other patch candidates and their test scope.

See the [changelog](CHANGELOG.md), [import manifest](MANIFEST.md), and [file licenses](LICENSES.md).
