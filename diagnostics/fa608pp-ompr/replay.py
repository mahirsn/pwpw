"""Replay BIOS 311 AML for the OMPR=3 candidate. Unmodified tables, memory-backed regions."""
import argparse
from pathlib import Path
import re, subprocess
from uuid import UUID
port, gpu, ec = r"\_SB.PCI0.GPP0", r"\_SB.PCI0.GPP0.PEGP", r"\_SB.PCI0.SBRG.EC0"
pep = r"\_SB.PEP._DSM"
ms = "(" + UUID("11e00d56-ce64-47ce-837b-1f898f9aa461").bytes_le.hex(" ") + ")"
STATE = {"DGPS": gpu+".DGPS", "OMPR": gpu+".OMPR", "GSTA": port+".GSTA", "TDGC": port+".TDGC",
         "_PSC": gpu+"._PSC", "VIUF": ec+".VIUF"}
TABLES = ("DSDT", "SSDT1", "SSDT7", "SSDT4", "SSDT9", "SSDT19")


def nvop(opce, flch=1):
    v = flch | (opce << 24)              # Same argument as fa608pp_ompr: DVSC=0 leaves GPRF unchanged.
    return f"0 0x100 0x1a ({v.to_bytes(4, 'little').hex(' ')})"


def script(steps, viuf, reset=1):
    ev = [("seed", r"\M04E", "0xb62e3018 4 0xf0000000"), ("seed", r"\M04E", "0xb5b89000 0x20 0xe0000000"),
          ("seed", r"\M04C", f"0x100 0x28 {reset << 7:#x}"), ("seed", r"\M04C", "0xfedd8300 0xb8 8"),
          ("seed", r"\M04C", f"0xfedd8300 8 {2 if viuf else 0}"),
          # Link up for L23D: GPP0 LNKSTA (ECAM 0xf0009000+0x6a) speed 4, DLLLA=1; SMN data reads 0x10 (LC state L0).
          ("seed", r"\M04D", "0xf0009000 0x6a 0x2004"), ("seed", r"\M04E", "0xf0000000 0xbc 0x10")]
    for label, kind, arg in steps:
        if kind == "nvop":
            ev.append((label, gpu+".NVOP", nvop(*arg)))
        elif kind == "nvjt":
            ev.append((label, gpu+".NVJT", "0 0x100 3 " + arg))
        elif kind == "ms-entry":
            ev += [(label, pep, f"{ms} 0 {f} [ ]") for f in (3, 7, 5)]
        elif kind == "ms-exit":
            ev += [(label, pep, f"{ms} 0 {f} [ ]") for f in (6, 8, 4)]
        elif kind == "reset":
            ev.append((label, r"\M04C", f"0x100 0x28 {arg << 7:#x}"))
        else:
            ev.append((label, gpu+"."+kind, ""))
        ev += [(label+":"+k, o, "") for k, o in STATE.items()]
    return ev


CASES = {
    # name: (VIUF, steps)
    "today-ompr2": (0, [("ps3", "_PS3", None), ("entry", "ms-entry", None), ("exit", "ms-exit", None), ("ps0", "_PS0", None)]),
    # acpiexec memory does not mirror the driven GPIO output into its input bit; "pin" models a
    # pin that follows POFF's REST=0, as an output-enabled AMD GPIO does on hardware.
    "ompr3-full": (0, [("nvop", "nvop", (3,)), ("ps3", "_PS3", None), ("pin", "reset", 0), ("entry", "ms-entry", None),
                       ("exit", "ms-exit", None), ("ps0", "_PS0", None)]),
    "ompr3-reset-rises": (0, [("nvop", "nvop", (3,)), ("ps3", "_PS3", None), ("pin", "reset", 0), ("entry", "ms-entry", None),
                              ("exit", "ms-exit", None), ("ext", "reset", 1), ("ps0", "_PS0", None)]),
    "ompr3-viuf1": (1, [("nvop", "nvop", (3,)), ("ps3", "_PS3", None), ("ps0", "_PS0", None)]),
    "ompr3-gc6-pending": (0, [("nvop", "nvop", (3,)), ("nvjt", "nvjt", "(00 40 02 00)"), ("ps3", "_PS3", None),
                              ("ps0", "_PS0", None)]),
    "ompr3-cancel": (0, [("nvop", "nvop", (3,)), ("undo", "nvop", (2,)), ("ps3", "_PS3", None), ("ps0", "_PS0", None)]),
}


def run(vm, viuf, steps):
    ev = script(steps, viuf)
    lines = ["trace method"] + [f"evaluate {n} {a}".rstrip() for _, n, a in ev] + ["quit"]
    out = subprocess.run(vm, input="\n".join(lines) + "\n", text=True, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, timeout=240, check=True).stdout
    assert "6 ACPI AML tables successfully acquired and loaded" in out, out[-2000:]
    bad = re.findall(r".*(?:ACPI Error|ACPI Warning|failed with status|AE_NOT|AE_AML|Aborting method).*", out)
    blocks = re.split(r"(?m)^Evaluating (\S+)\s*\n", out)
    assert blocks[1::2] == [n for _, n, _ in ev]
    state, calls = {}, {}
    for (label, name, _), block in zip(ev, blocks[2::2], strict=True):
        if ":" in label:
            step, key = label.split(":")
            m = re.search(r"\[Integer\] = ([0-9A-Fa-f]{16})", block)
            state.setdefault(step, {})[key] = int(m[1], 16) if m else None
        elif label != "seed":
            begins = re.findall(r"Method Begin \[([^\]]+)\]", block)
            calls.setdefault(label, []).extend(b.rsplit(".", 1)[-1] for b in begins
                                               if b.startswith(port) and not b.startswith(port+".PEGP.NV"))
    return state, calls, bad, out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables", type=Path, help="Directory with the six original BIOS 311 AML tables")
    parser.add_argument("--output", type=Path, help="Existing directory for replay output")
    args = parser.parse_args()
    tables = args.tables.resolve()
    for table in TABLES:
        if not (tables / table).is_file():
            parser.error(f"missing table: {tables / table}")
    vm = ["bwrap", "--unshare-user", "--unshare-pid", "--unshare-ipc", "--unshare-uts", "--cap-drop", "ALL",
          "--die-with-parent", "--clearenv", "--setenv", "LC_ALL", "C", "--ro-bind", "/usr", "/usr",
          "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64", "--dir", "/dev", "--dir", "/sys",
          "--tmpfs", "/tmp", "--ro-bind", tables, "/aml", "--chdir", "/tmp", "/usr/bin/acpiexec", "-r", "-di", "-fv", "0"]
    vm += ["/aml/" + t for t in TABLES]
    results = {}
    for name, (viuf, steps) in CASES.items():
        state, calls, bad, raw = run(vm, viuf, steps)
        results[name] = (state, calls)
        if args.output:
            (args.output / f"{name}.txt").write_text(raw)
        print(f"== {name} (VIUF={viuf})" + (f"  AML errors: {len(bad)}" if bad else ""))
        for b in bad[:3]:
            print("   !", b.strip()[:160])
        for step, s in state.items():
            print(f"   {step:6} " + " ".join(f"{k}={v}" for k, v in s.items()),
                  "| calls:", "/".join(dict.fromkeys(calls.get(step, []))) or "-")
    return results


if __name__ == "__main__":
    main()
