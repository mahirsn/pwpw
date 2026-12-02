# CPU frequency cap after AC reconnect

## Verified

On AC reconnect, `asusd` started `nvidia-powerd` before `power-profiles-daemon` re-enabled boost. The [CPUFreq trace](../diagnostics/cpu-frequency/nvpd-io.bt) showed `nvidia-powerd` read the boost-off `scaling_max_freq` of 2,401 MHz at startup. It wrote that same value back as the user cap. The user cap stayed in place after boost returned.

All three physical AC unplug and reconnect tests passed with both drop-ins. All 32 CPUFreq policies returned to a cap of 5,386 MHz. Systemd reported a start limit of five starts per five minutes. The packaged unit used a five-start burst with an infinite interval.

A manual start in Power Saver reached the roughly 10-second wait limit and left the low cap in place.

The repository contains [wait-for-boost.conf](../systemd/nvidia-powerd.service.d/wait-for-boost.conf) and [start-limit.conf](../systemd/nvidia-powerd.service.d/start-limit.conf).

1. To remove the drop-ins, delete both files from `/etc/systemd/system/nvidia-powerd.service.d/`.
2. Run `systemctl daemon-reload`.

## Experimental / hypotheses

Boot ordering and a real `nvidia-powerd` crash loop with the new start limit remain untested. The Power Saver edge case remains untested for a physical AC reconnect that stays in Power Saver for more than 10 seconds.
