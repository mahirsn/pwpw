#!/usr/bin/bash
# One E7 s2idle cycle with fa608pp_aml. Run only as a system service:
#   systemd-run --unit=pwaml-cycle -p Type=exec -p RuntimeMaxSec=2400 /usr/bin/bash run-cycle.sh ID [ompr]
# "ompr" also loads the OMPR module (OMPR=3 workaround).
# Based on the E7 revoke-trace runner. Changes: AML probe, no terminal, no remote key,
# evidence copied to an SSH observer, normal poweroff after a critical fault.
set -Eeuo pipefail
umask 077

here=$(cd -- "$(dirname -- "$0")" && pwd)
base=$(realpath "$here/../..")
id=${1:?}
mode=${2:-probe}
[[ "$mode" = probe || "$mode" = ompr ]]
[[ "$id" =~ ^E7-(AML|OMPR)-[0-9]{8}T[0-9]{6}Z-([0-9a-f-]{36})$ ]]
out=$base/reports/aml-physical/$id
run=$out/results
trace=/sys/kernel/tracing/instances/pwaml-${BASH_REMATCH[2]:0:8}
alarm=/sys/class/rtc/rtc0/wakealarm
rtc=/sys/class/rtc/rtc0/since_epoch
unit=pwtrace-reboot-inhibit.service
remote=/mnt/ssd/power-warden-recovery/experiments/$id
observer=${PW_OBSERVER:?Set PW_OBSERVER to the SSH destination}
run_user=${PW_RUN_USER:?Set PW_RUN_USER to the local desktop and SSH account}
expected_file=${PW_EXPECTED:-$here/expected.json}
probe=${PW_AML_MODULE:-$here/module/fa608pp_aml.ko}
observer_ssh() {
    timeout 60 runuser -u "$run_user" -- ssh -o BatchMode=yes -o ConnectTimeout=5 -- "$observer" "$@"
}

# Preconditions. Nothing changes before this block passes, except loading the probe.
test "$(id -u)" = 0
test -z "${DISPLAY-}${WAYLAND_DISPLAY-}"
test -n "${INVOCATION_ID-}"
test ! -e "$out"
python3 -I - "$here" "$expected_file" "$probe" <<'PY'
import hashlib, json, os, sys
from pathlib import Path
here = Path(sys.argv[1]); e = json.loads(Path(sys.argv[2]).read_text())
def bid(p):
    d = Path(p).read_bytes(); i = 0
    while i + 12 <= len(d):
        n, s, t = (int.from_bytes(d[i+k:i+k+4], "little") for k in (0, 4, 8)); i += 12
        q = i + ((n+3) & ~3)
        if t == 3 and d[i:i+n] == b"GNU\0": return d[q:q+s].hex()
        i = q + ((s+3) & ~3)
sha = lambda b: hashlib.sha256(b).hexdigest()
assert os.uname().release == e["release"], "release"
assert bid("/sys/kernel/notes") == e["kernel"], "kernel build ID"
stub = Path("/sys/firmware/efi/efivars/StubImageIdentifier-4a67b082-0a4c-41cf-b6c7-440b29bb8c4f")
assert stub.read_bytes()[4:].decode("utf-16-le").rstrip("\0").lower() == e["uki"].lower(), "UKI"
assert sha(Path("/proc/cmdline").read_text().strip().encode()) == e["cmdline"], "cmdline"
assert sha((here/"filters.txt").read_bytes()) == e["filters"], "filters"
assert sha(Path(sys.argv[3]).read_bytes()) == e["module_sha256"], "module file"
for m, b in e["modules"].items():
    if m != "fa608pp_aml":
        assert bid(f"/sys/module/{m}/notes/.note.gnu.build-id") == b, m
PY
[[ -d /sys/module/fa608pp_aml ]] || insmod "$probe"
test "$(od -An -j16 -v -tx1 /sys/module/fa608pp_aml/notes/.note.gnu.build-id | tr -d ' \n')" = \
     "$(python3 -I -c 'import json,sys;print(json.load(open(sys.argv[1]))["modules"]["fa608pp_aml"])' "$expected_file")"
if [[ "$mode" = ompr ]]; then
    ompr=${PW_OMPR_MODULE:-$base/fixes/fa608pp-ompr/fa608pp_ompr.ko}
    test "$(sha256sum "$ompr" | cut -d' ' -f1)" = \
         "$(python3 -I -c 'import json,sys;print(json.load(open(sys.argv[1]))["ompr_sha256"])' "$expected_file")"
fi
test ! -d /sys/module/fa608pp_ompr
grep -Fq '[s2idle]' /sys/power/mem_sleep
grep -Fq '[none]' /sys/power/pm_test
test "$(cat /sys/power/pm_async)" = 1
test "$(cat /sys/bus/pci/devices/0000:01:00.0/power/control)" = on
test "$(basename "$(readlink /sys/bus/platform/devices/AMDI0008:00/driver)")" = amd_pmc
test "$(cat /sys/class/power_supply/ACAD/online)" = 1
test "$(cat /sys/firmware/acpi/platform_profile)" = performance
test "$(cat /sys/class/firmware-attributes/asus-armoury/attributes/gpu_mux_mode/current_value)" = 0
test "$(cat /sys/class/firmware-attributes/asus-armoury/attributes/dgpu_disable/current_value)" = 0
test "$(cat /sys/devices/system/cpu/vulnerabilities/spec_rstack_overflow)" = 'Mitigation: Safe RET'
test "$(find /sys/kernel/iommu_groups -mindepth 1 -maxdepth 1 | wc -l)" = 25
test -z "$(cat "$alarm")"
systemctl is-active --quiet "$unit"
systemd-inhibit --list --no-pager | grep -Eq 'Power Warden.*sleep.*block'
observer_ssh "test -d /mnt/ssd/power-warden-recovery/experiments && test ! -e '$remote' && mkdir '$remote'"
mkdir -p -m 755 "$base/reports/aml-physical"
mkdir -m 700 "$out" "$run"
smartctl -a -j /dev/nvme0n1 > "$run/smart-before.json" || true
python3 -I - "$run/smart-before.json" <<'PY'
import json, sys
s = json.load(open(sys.argv[1]))["nvme_smart_health_information_log"]
assert s["media_errors"] == 0 and s["critical_warning"] == 0, s
print("SMART before:", {k: s[k] for k in ("unsafe_shutdowns", "media_errors", "critical_warning", "num_err_log_entries")})
PY

kprobes=0 created=0 mark_started=0 restore=0 digit= digit_start= alarm_value= status=0 critical=0
inhibitor_restore() {
    if ((restore)); then
        systemctl start "$unit" && systemd-inhibit --list --no-pager | grep -Eq 'Power Warden.*sleep.*block' || return 1
        restore=0
    fi
    if [[ -n "$digit" && -r "/proc/$digit/stat" && "$(awk '{print $22}' "/proc/$digit/stat")" = "$digit_start" ]]; then
        kill -CONT "$digit"
    fi
    digit=
}
cleanup() {
    local rc=$?
    trap - EXIT
    set +e
    inhibitor_restore || { echo 'ERROR: sleep inhibitor could not be restored.'; rc=1; }
    if [[ -n "$alarm_value" && "$(cat "$alarm")" = "$alarm_value" ]]; then printf '0\n' > "$alarm"; fi
    # The candidate must not stay armed for later suspends.
    [[ -d /sys/module/fa608pp_ompr ]] && rmmod fa608pp_ompr
    if ((created)); then
        printf '0\n' > "$trace/tracing_on"
        if ((mark_started)) && [[ ! -s "$run/raw-trace.txt" ]]; then cat "$trace/trace" > "$run/raw-trace.txt"; fi
        if ((kprobes)); then
            printf '!hist:keys=common_pid,us:sort=common_pid\n' > "$trace/events/pwaml/os_stall/trigger"
            for e in os_sleep ns_eval aml_exec aml_done sleep_done; do printf '0\n' > "$trace/events/pwaml/$e/enable"; done
        fi
        rmdir "$trace"
    fi
    if ((kprobes)); then
        for e in os_sleep os_stall ns_eval aml_exec aml_done sleep_done; do printf -- '-:pwaml/%s\n' "$e" >> /sys/kernel/tracing/kprobe_events; done
    fi
    printf '%s\n' "$rc" > "$run/runner-exit"
    chown -R "$run_user:" "$out"
    sync -f "$run"
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT HUP
trap 'exit 143' TERM

stats() {
    local item
    for item in "$trace"/per_cpu/cpu*/stats; do
        printf '%s\n' "${item%/stats}"
        cat "$item"
    done
}
markers() {
    local stamp
    stamp=$(date +%s.%N)
    printf '%s %s A realtime=%s\n' "$id" "$1" "$stamp" > "$trace/trace_marker"
    printf '<6>%s %s B realtime=%s\n' "$id" "$1" "$stamp" > /dev/kmsg
    printf '%s %s C realtime=%s\n' "$id" "$1" "$stamp" > "$trace/trace_marker"
}
sleep_counters() {
    for item in /sys/power/pm_wakeup_irq /sys/power/suspend_stats/{last_hw_sleep,total_hw_sleep}; do
        [[ -r "$item" ]] && printf '%s %s\n' "$item" "$(cat "$item" 2>/dev/null)"
    done
    cat /proc/interrupts
}

mkdir "$trace"
created=1
printf '0\n' > "$trace/tracing_on"
printf 'nop\n' > "$trace/current_tracer"
printf 'global\n' > "$trace/trace_clock"
printf '1024\n' > "$trace/buffer_size_kb"  # all-device PM callbacks and ACPICA probes
printf '0\n' > "$trace/options/overwrite"
mapfile -t rows < <(grep -E '^(power|iommu|nvidia_modeset|fa608pp)/[a-z0-9_]+: ' "$here/filters.txt")
test "${#rows[@]}" = 16
for row in "${rows[@]}"; do
    event=${row%%:*}
    expected=${row#*: }
    node="$trace/events/$event"
    cp "$node/format" "$run/${event##*/}.format"
    if [[ "$expected" != none ]]; then printf '%s\n' "$expected" > "$node/filter"; fi
    test "$(cat "$node/filter")" = "$expected"
    printf '1\n' > "$node/enable"
    test "$(cat "$node/enable")" = 1
done
printf '%s\n' "${rows[@]}" > "$run/filters.txt"
# Timing of the AML waits in _PS0 (read only): each AML Sleep() is one event, Stall() is only counted.
grep -qE '^[pr]:pwaml/' /sys/kernel/tracing/kprobe_events && exit 1
kprobes=1
# ACPICA (read only): ns_eval = evaluation request, before the interpreter lock; aml_exec/aml_done = method run
# with the lock held (names of method, parent, grandparent); sleep_done = AML Sleep() returned and lock reacquired.
{
    printf 'p:pwaml/os_sleep acpi_os_sleep ms=%%di:u64\np:pwaml/os_stall acpi_os_stall us=%%di:u32\n'
    printf 'p:pwaml/ns_eval acpi_ns_evaluate pfx=+12(+0(%%di)):u32 path=+8(%%di):string\n'
    printf 'p:pwaml/aml_exec acpi_ps_execute_method m=+12(+24(%%di)):u32 p=+12(+16(+24(%%di))):u32 pp=+12(+16(+16(+24(%%di)))):u32\n'
    printf 'r:pwaml/aml_done acpi_ps_execute_method ret=$retval:s32\nr:pwaml/sleep_done acpi_ex_system_do_sleep\n'
} >> /sys/kernel/tracing/kprobe_events
for e in os_sleep ns_eval aml_exec aml_done sleep_done; do printf '1\n' > "$trace/events/pwaml/$e/enable"; done
printf 'hist:keys=common_pid,us:sort=common_pid\n' > "$trace/events/pwaml/os_stall/trigger"
cursor=$(journalctl -kb -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p')
test -n "$cursor"
{
    date -Is
    uname -r
    printf 'Mode: %s\n' "$mode"
    printf 'Boot ID: %s\nJournal cursor: %s\n' "$(cat /proc/sys/kernel/random/boot_id)" "$cursor"
    cat /proc/cmdline /sys/power/{mem_sleep,pm_test,pm_async}
    cat "$trace"/{trace_clock,buffer_size_kb,buffer_total_size_kb,options/overwrite}
    cat /sys/class/power_supply/{ACAD/online,BAT1/capacity}
    systemctl show nvidia-powerd.service -p ActiveState -p SubState
    cat /sys/firmware/acpi/platform_profile
    sort /sys/devices/system/cpu/cpufreq/policy*/scaling_max_freq | uniq -c
    ip -br link
    lsusb
    sleep_counters
} > "$run/before.txt"
test "$(cat "$trace/options/overwrite")" = 0
grep -Fq '[global]' "$trace/trace_clock"
test "$(cat "$trace/buffer_size_kb")" -ge 1024
cat /sys/module/fa608pp_aml/parameters/missed > "$run/missed-before"
stats > "$run/stats-before.txt"
journalctl --sync
sync -f "$run"
mapfile -t digits < <(pgrep -u "$run_user" -x digit)
test "${#digits[@]}" = 1
digit=${digits[0]}
test "$(readlink "/proc/$digit/exe")" = /usr/bin/digit
digit_start=$(awk '{print $22}' "/proc/$digit/stat")
kill -STOP "$digit"
sleep 0.2
grep -Eq '^State:[[:space:]]+T' "/proc/$digit/status"
if [[ "$mode" = ompr ]]; then
    insmod "$ompr"
    test "$(od -An -j16 -v -tx1 /sys/module/fa608pp_ompr/notes/.note.gnu.build-id | tr -d ' \n')" = \
         "$(python3 -I -c 'import json,sys;print(json.load(open(sys.argv[1]))["ompr_build_id"])' "$expected_file")"
    # Arm only if PG00._OFF would take the full POFF branch; otherwise this cycle would repeat path A.
    dmesg | grep -F 'fa608pp_ompr: init:' | tail -n1 | tee "$run/ompr-init.txt" |
        grep -Fq 'init: OMPR=2 DGPS=0 TDGC=0 GSTA=1 VIUF=0'
fi
restore=1
systemctl stop "$unit"
test -z "$(cat "$alarm")"
printf '1\n' > "$trace/tracing_on"
mark_started=1
markers START
printf '+120\n' > "$alarm"
alarm_value=$(cat "$alarm")
rtc_now=$(cat "$rtc")
(( alarm_value >= rtc_now + 118 && alarm_value <= rtc_now + 121 ))
printf 'One request: %s RTC=%s now=%s\n' "$id" "$alarm_value" "$rtc_now" | tee "$run/request.txt"
systemctl start suspend.target || status=$?
markers END
printf '0\n' > "$trace/tracing_on"
cat "$trace/trace" > "$run/raw-trace.txt"
stats > "$run/stats-after.txt"
cat /sys/module/fa608pp_aml/parameters/missed > "$run/missed-after"
cat "$trace/events/pwaml/os_stall/hist" > "$run/stall-hist.txt" || true
printf '!hist:keys=common_pid,us:sort=common_pid\n' > "$trace/events/pwaml/os_stall/trigger" || true
for e in os_sleep ns_eval aml_exec aml_done sleep_done; do printf '0\n' > "$trace/events/pwaml/$e/enable" || true; done
sync -f "$run"
inhibitor_restore
[[ -d /sys/module/fa608pp_ompr ]] && rmmod fa608pp_ompr
if [[ "$(cat "$alarm")" = "$alarm_value" ]]; then printf '0\n' > "$alarm"; fi
alarm_value=
{
    date -Is
    printf 'suspend.target exit=%s\n' "$status"
    sleep_counters
    systemd-inhibit --list --no-pager | grep -E 'Power Warden.*sleep.*block'
    printf 'RTC alarm after cleanup: %s\n' "$(cat "$alarm")"
} > "$run/after.txt" || true
sleep 5
{
    timeout 15 nvidia-smi --query-gpu=name,pstate,pcie.link.gen.current,pcie.link.width.current --format=csv,noheader
    printf 'nvidia-smi exit=%s\n' "$?"
    for d in /sys/class/drm/card*-eDP-*; do printf '%s status=%s enabled=%s\n' "$d" "$(cat "$d/status")" "$(cat "$d/enabled")"; done
    printf 'HDA 01:00.1 driver=%s runtime=%s\n' "$(basename "$(readlink /sys/bus/pci/devices/0000:01:00.1/driver)")" \
        "$(cat /sys/bus/pci/devices/0000:01:00.1/power/runtime_status)"
    grep -i nvidia /proc/asound/cards
} > "$run/gpu-after.txt" 2>&1 || true
dmesg --raw --time-format=raw > "$run/dmesg.raw"
journalctl --sync
journalctl -kb --after-cursor="$cursor" -o short-monotonic --no-pager > "$run/kernel-journal.txt"
journalctl -kb --after-cursor="$cursor" -o export --no-pager > "$run/kernel-journal.export"
awk -v id="$id" 'index($0,id " START B"){capture=1} capture' "$run/dmesg.raw" > "$run/cycle-kmsg.txt"
# NVMe IO_PAGE_FAULTs appear in every cycle, also with a working GPU; record them, do not power off for them.
if grep -Eiq '0000:01:00[.][01].*device inaccessible|NVRM: Xid|Oops:' "$run/cycle-kmsg.txt" ||
    grep -Eq '0000:01:00[.][01].*pmcsr=0xffff' "$run/raw-trace.txt"; then
    critical=1
fi
btrfs device stats / > "$run/btrfs-after.txt" || true
for f in /sys/fs/ext4/nvme0n1p3/{errors_count,warning_count}; do printf '%s=%s\n' "$f" "$(cat "$f")"; done > "$run/ext4-after.txt" || true
grep -F 'fa608pp_ompr: resumed' "$run/cycle-kmsg.txt" > "$run/ompr-after.txt" || true
# Real storage faults stop the session too; the two NVMe IOMMU faults alone do not.
storage=0
if grep -Eiq 'nvme.*(timeout|I/O error|controller is down|Removing after probe failure|resetting controller)|I/O error, dev nvme|BTRFS (error|critical)|EXT4-fs error' "$run/cycle-kmsg.txt" ||
    awk '$2 != 0 {bad=1} END {exit !bad}' "$run/btrfs-after.txt" ||
    ! grep -q 'errors_count=0$' "$run/ext4-after.txt"; then
    storage=1
    critical=1
fi
printf '%s\n' "$storage" > "$run/storage-critical"
printf '%s\n' "$critical" > "$run/critical"
python3 -I - "$here" "$run" <<'PY' | tee "$run/aml-path.txt" || true
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from classify import classify
r = Path(sys.argv[2])
print(classify(*[(r/n).read_text(errors="replace") for n in ("raw-trace.txt", "stats-before.txt", "stats-after.txt")],
               *[int((r/n).read_text()) for n in ("missed-before", "missed-after")]))
PY
grep -c 'aml_compare:' "$run/raw-trace.txt" > "$run/aml-samples" || true
if ((critical)); then
    printf 'SMART deferred until a safe recovery boot.\n' > "$run/smart-after-deferred.txt"
else
    timeout 10 smartctl -a -j /dev/nvme0n1 > "$run/smart-after.json" || true
fi
printf 'Capture complete. critical=%s storage=%s path=%s\n' "$critical" "$storage" "$(cat "$run/aml-path.txt" 2>/dev/null)"

# Keep a local copy first, then a verified copy on the SSH observer.
(cd "$run" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
tar -C "$out" -cf "$out/evidence.tar" results
sha256sum "$out/evidence.tar" > "$out/evidence.sha256"
chown -R "$run_user:" "$out"
sync -f "$out"
sum=$(cut -d ' ' -f1 "$out/evidence.sha256")
remote_ok=0
for try in $(seq 20); do
    if observer_ssh "cd '$remote' && cat > evidence.tar.incoming && printf '%s  evidence.tar.incoming\n' '$sum' | sha256sum -c - && mv -T evidence.tar.incoming evidence.tar && sync" < "$out/evidence.tar"; then
        remote_ok=1
        break
    fi
    sleep 30
done
printf 'remote_verified=%s tries=%s\n' "$remote_ok" "$try" | tee "$out/transfer.txt"
sync -f "$out"
if ((critical)); then
    # The GPU does not come back in this state. The local copy is already on disk.
    echo 'GPU lost or storage fault: requesting a normal poweroff.'
    systemctl --no-block poweroff
fi
