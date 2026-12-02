"""Classify a single GPU noirq resume using positive, task-local AML samples."""
import re
from pathlib import Path
import sys

ANCHOR = "0000:01:00.0"
LINE = re.compile(r"-(\d+)\s+\[\d+\].*?\d+\.\d+: (\w+): (.*)$")
SAMPLE = re.compile(r"offset=(0x[\da-f]+) lhs=(0x[\da-f]+) rhs=(0x[\da-f]+)$")


def decide(samples):
    offsets = [(offset, rhs) for offset, lhs, rhs in samples]
    values = [lhs for offset, lhs, rhs in samples]
    a = [(9, 0)]
    b = a + [(0x4d, 0)]
    c = b + [(0x7d, 1), (0x94, 3), (0xc5, 4)]
    if offsets == a and values[0] == 0:
        return "A"
    # OMPR=3 candidate: DGPS=1, GSTA=0, TDGC=0, so PG00._ON takes the full PON branch.
    if offsets == b + [(0x7d, 1)] and values[0] and values[1:] == [0, 0]:
        return "PON"
    if offsets == b and values[0] and values[1] == 1:
        return "B"
    if (offsets == c and values[0] and values[1:3] == [0, 1]
            and values[3] == values[4] and values[3] not in (3, 4)):
        return "C"
    return "indeterminate"


def classify(trace, stats_before, stats_after, missed_before, missed_after):
    for stats in (stats_before, stats_after):
        for key in ("overrun", "commit overrun", "dropped events"):
            counts = re.findall(r"^" + key + r": (\d+)$", stats, re.M)
            if len(counts) != 32 or any(map(int, counts)):
                return "indeterminate"
    total = re.search(r"entries-in-buffer/entries-written:\s*(\d+)/(\d+)", trace)
    if not total or int(total[1]) != int(total[2]) or missed_before != missed_after:
        return "indeterminate"
    task = None
    section = "before"
    samples = []
    for line in trace.splitlines():
        m = LINE.search(line)
        if not m:
            continue
        pid, event, data = m.groups()
        if event == "device_pm_callback_start" and ANCHOR in data and "noirq bus [resume]" in data:
            if section != "before":
                return "indeterminate"
            task, section = pid, "aml"
        elif pid == task:
            if event == "aml_compare" and section == "aml":
                args = SAMPLE.fullmatch(data)
                if not args:
                    return "indeterminate"
                samples.append(tuple(int(x,16) for x in args.groups()))
            elif data == "PEGP _PS0 state=0 ret=0" and event == "acpi_power_path" and section == "aml":
                section = "pmcsr"
            elif event == "pci_power_up_pmcsr" and data.startswith(ANCHOR + " ") and section == "pmcsr":
                section = "done"
            elif event == "device_pm_callback_end" and ANCHOR in data and section != "done":
                return "indeterminate"
    return decide(samples) if section == "done" else "indeterminate"


if __name__ == "__main__":
    p = Path(sys.argv[1])
    result = classify(*[(p/n).read_text() for n in ("trace", "stats-before", "stats-after")],
                      *[int((p/n).read_text()) for n in ("missed-before", "missed-after")])
    print(result)
    sys.exit(result == "indeterminate")
