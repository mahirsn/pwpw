#!/usr/bin/env bash
set -euo pipefail
test "$(id -u)" = 0
test "$(uname -r)" = 7.3.6-arch1-1-pwtrace-e7
test "$(od -An -j16 -v -tx1 /sys/module/nvidia_modeset/notes/.note.gnu.build-id | tr -d ' \n')" = 187905173874a7ac67d389421973c7620c637127
root=/sys/kernel/tracing
event=events/nvidia_modeset/nvkms_revoke
test -r "$root/$event/format"
global_before=$(cat "$root/$event/enable")
printf 'global_before=%s\n' "$global_before"
cat "$root/$event/format"
for field in cookie gpu_id has_device enter; do
    grep -Eq "field:.*[[:space:]]$field;" "$root/$event/format"
done
instance="$root/instances/nvrevoke_first_boot_$$"
mkdir "$instance"
cleanup() {
    rc=$?
    trap - EXIT
    set +e
    printf '0\n' > "$instance/tracing_on" || rc=1
    printf '0\n' > "$instance/$event/enable" || rc=1
    rmdir "$instance" || rc=1
    test ! -e "$instance" || rc=1
    global_after=$(cat "$root/$event/enable")
    test "$global_after" = "$global_before" || rc=1
    printf 'global_after=%s cleanup_exit=%s\n' "$global_after" "$rc"
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
printf '0\n' > "$instance/tracing_on"
test "$(cat "$instance/tracing_on")" = 0
test "$(cat "$instance/$event/enable")" = 0
printf '0 to 1: '
printf '1\n' > "$instance/$event/enable"
test "$(cat "$instance/$event/enable")" = 1
printf 'OK\n1 to 0: '
printf '0\n' > "$instance/$event/enable"
test "$(cat "$instance/$event/enable")" = 0
printf 'OK\n'
