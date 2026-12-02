#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Verify the nvidia-powerd wait-for-boost drop-in.
set -u
D=$(dirname "$(readlink -f "$0")"); L=$D/verify.log; C=/sys/devices/system/cpu/cpufreq
log(){ echo "$(date +%T.%N | cut -c1-12) $*" | tee -a "$L"; }
snap(){ log "SNAP $1 profile=$(powerprofilesctl get) pboost=$(cat $C/policy*/boost | sort | uniq -c | xargs)" \
  "max=$(cat $C/policy*/scaling_max_freq | sort | uniq -c | xargs) nvpd=$(systemctl is-active nvidia-powerd)"; }
uncap(){ systemctl stop nvidia-powerd; for p in $C/policy*; do cat $p/cpuinfo_max_freq > $p/scaling_max_freq; done
  systemctl reset-failed nvidia-powerd 2>/dev/null; systemctl start nvidia-powerd; sleep 2; }
: > "$L"; rm -f "$D/verify-trace.log"
bpftrace -o "$D/verify-trace.log" "$D/nvpd-io.bt" 2>/dev/null & BT=$!
read -r uptime _ < /proc/uptime
# /proc/uptime reports seconds with two decimal places.
deadline=$((10#${uptime/./} + 3000))
while :; do
  if ! kill -0 "$BT" 2>/dev/null; then
    echo "bpftrace exited before it was ready." >&2
    exit 1
  fi
  read -r uptime _ < /proc/uptime
  if (( 10#${uptime/./} >= deadline )); then
    echo "bpftrace did not become ready within 30 seconds." >&2
    kill -KILL "$BT" 2>/dev/null
    exit 1
  fi
  grep -q C3_READY "$D/verify-trace.log" 2>/dev/null && break
  sleep 0.2
done
for d in 0.3 1.0 2.0; do
  uncap; snap "V1-$d-restored"; systemctl stop nvidia-powerd; powerprofilesctl set power-saver; sleep 2; snap "V1-$d-saver"
  systemctl reset-failed nvidia-powerd 2>/dev/null; log "V1 start --no-block, performance after $d s"
  systemctl start --no-block nvidia-powerd; sleep $d; powerprofilesctl set performance; sleep 4; snap "V1-$d-perf"
done
log "V3 profile round trip with daemon running"
for p in balanced power-saver balanced performance; do powerprofilesctl set $p; sleep 3; snap "V3-$p"; done
log "V2 blocking start in power-saver"; systemctl stop nvidia-powerd; powerprofilesctl set power-saver; sleep 2
systemctl reset-failed nvidia-powerd; t0=$(date +%s.%N); systemctl start nvidia-powerd; log "V2 start took $(echo "$(date +%s.%N) - $t0" | bc) s"
sleep 2; snap V2-saver; powerprofilesctl set performance; sleep 3; snap V2-perf
log "restore"; uncap; snap final; systemctl reset-failed nvidia-powerd 2>/dev/null
kill -INT $BT; wait $BT; log end
