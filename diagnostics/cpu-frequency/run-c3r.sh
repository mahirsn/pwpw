#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# C3 repeat: N x (restore with boost=1 -> start in power-saver -> performance).
set -u
D=$(dirname "$(readlink -f "$0")"); L=$D/experiment.log; C=/sys/devices/system/cpu/cpufreq; N=${1:-3}
log(){ echo "$(date +%T.%N | cut -c1-12) $*" | tee -a "$L"; }
snap(){ log "SNAP $1 profile=$(powerprofilesctl get) pboost=$(cat $C/policy*/boost | sort | uniq -c | xargs)" \
  "max=$(cat $C/policy*/scaling_max_freq | sort | uniq -c | xargs) nvpd=$(systemctl is-active nvidia-powerd)"; }
start(){ systemctl reset-failed nvidia-powerd 2>/dev/null; systemctl start nvidia-powerd; }
: > "$L"; rm -f "$D/trace.log"
bpftrace -o "$D/trace.log" "$D/nvpd-io.bt" 2>/dev/null & BT=$!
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
  grep -q C3_READY "$D/trace.log" 2>/dev/null && break
  sleep 0.2
done
for i in $(seq $N); do
  log "== cycle $i restore"; systemctl stop nvidia-powerd
  for p in $C/policy*; do cat $p/cpuinfo_max_freq > $p/scaling_max_freq; done
  start; sleep 3; snap "$i-restored"
  systemctl stop nvidia-powerd; powerprofilesctl set power-saver; sleep 3; snap "$i-saver"
  log "start in saver"; start; sleep 3; snap "$i-saver-started"
  powerprofilesctl set performance; sleep 3; snap "$i-perf"
done
kill -INT $BT; wait $BT; log end
