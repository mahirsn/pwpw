# NVIDIA revoke cleanup

## Verified

After GPU access failed on resume, a console restore error in NVIDIA 620.73.04 triggered a second revoke during display cleanup. The target Oops occurred in vblank cleanup. The [lifetime patch](../patches/nvidia/nvidia-revoke-lifetime.patch) keeps device and display objects alive until cleanup finishes.

In one hardware s2idle cycle with the lifetime patch and the [revoke tracepoint](../patches/experimental/nvidia-revoke-trace.patch), revoke returned without the target Oops. GPU and HDMI audio PCIe access still failed. Xid errors and nine `nvidia_dev_put` warnings remained.

The [E6 trace patch](../patches/linux/amd-pmc-pci-trace.patch) and [E7 trace extension](../patches/linux/amd-pmc-pci-trace-v2-e7.patch) recorded AMD PMC and PCI resume events in the experimental kernels.

## Experimental / hypotheses

- The lifetime patch remains a candidate after one hardware cycle. The revoke tracepoint is a separate diagnostic.
- The [partial vblank unwind patch](../patches/experimental/nvidia-vblank-unwind.patch) and [passive PCI read patch](../patches/linux/linux-pci-existing-reads.patch) passed [offline model checks](../tests/verify.py). Neither ran in that hardware cycle.
- The [earlier v2 trace patch](../patches/experimental/amd-pmc-pci-trace-v2.patch) is a separate experiment. The later E8 experiment with extra PCI configuration reads was canceled.
