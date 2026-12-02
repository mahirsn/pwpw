"""Check the review diffs in memory. Run both fixtures as user programs."""
import argparse
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PATCHES = HERE.parent / "patches"
PATCH_DIRS = {
    "nvidia-revoke-lifetime.patch": "nvidia",
    "nvidia-vblank-unwind.patch": "experimental",
    "linux-pci-existing-reads.patch": "linux",
}


def read_diff(base, patch):
    """Require every context and removed line to match at the stated position."""
    lines = (PATCHES / PATCH_DIRS[patch] / patch).read_text().splitlines(keepends=True)
    result = {}
    i = 0
    while i < len(lines):
        assert lines[i].startswith("diff --git ")
        path = lines[i + 1].removeprefix("--- a/").rstrip()
        assert lines[i + 2] == "+++ b/" + path + "\n"
        source = (base / path).resolve()
        assert source.is_relative_to(base.resolve())
        before = source.read_text().splitlines(keepends=True)
        candidate = []
        cursor = 0
        i += 3
        while i < len(lines) and lines[i].startswith("@@ "):
            m = re.match(r"@@ -(\d+),(\d+) \+(\d+),(\d+) @@", lines[i])
            start, old_len, new_start, new_len = map(int, m.groups())
            assert cursor <= start - 1
            candidate.extend(before[cursor:start - 1])
            assert len(candidate) == new_start - 1
            cursor = start - 1
            i += 1
            while i < len(lines) and lines[i][0] in " +-":
                op, data = lines[i][0], lines[i][1:]
                if op != "+":
                    assert before[cursor] == data
                    cursor += 1
                if op != "-":
                    candidate.append(data)
                i += 1
            assert cursor == start - 1 + old_len
            assert len(candidate) == new_start - 1 + new_len
        candidate.extend(before[cursor:])
        result[path] = ("".join(before), "".join(candidate))
    return result


def extract(code, name):
    start = re.search(rf"^[A-Za-z_][\w *]*\b{name}\(", code, re.M).start()
    end = re.search(r"^\}", code[start:], re.M).end()
    return code[start:start + end]


def main():
    if not __debug__:
        raise SystemExit("Run without -O to keep the verification assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("linux", type=Path, help="Linux 7.3.6 source with the E6 and E7 patches applied")
    parser.add_argument("nvidia", type=Path, help="Unmodified NVIDIA 620.73.04 source")
    args = parser.parse_args()
    roots = {"linux-7.3.6": args.linux.resolve(), "open-gpu-kernel-modules-620.73.04": args.nvidia.resolve()}
    for line in (HERE / "BASE-SHA256SUMS").read_text().splitlines():
        digest, filename = line.split("  ", 1)
        tree, _, name = filename.partition("/")
        root = roots[tree]
        path = (root / name).resolve()
        assert path.is_relative_to(root)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    nv = args.nvidia
    linux = args.linux
    revoke_files = read_diff(nv, "nvidia-revoke-lifetime.patch")
    _, revoke = revoke_files["src/nvidia-modeset/src/nvkms.c"]
    ((_, vblank),) = read_diff(nv, "nvidia-vblank-unwind.patch").values()
    pci_files = read_diff(linux, "linux-pci-existing-reads.patch")
    before, after = pci_files["drivers/pci/pci.c"]
    operations = r'\b(?:pci_(?:read|write)_config_\w+|platform_pci_get_power_state)\('
    assert re.findall(operations, before) == re.findall(operations, after)
    # Reconstruct the old functions after removing only the sampling statements.
    update = extract(after, "pci_update_current_state")
    update = update.replace("\t\tint offset = dev->pm_cap + PCI_PM_CTRL;\n", "")
    update = update.replace("\t\tint ret;\n", "").replace(
        "ret = pci_read_config_word(dev, offset", "pci_read_config_word(dev, dev->pm_cap + PCI_PM_CTRL")
    update = update.replace("\t\tpci_trace_fa608pp_read(dev, offset, ret, pmcsr);\n", "")
    assert update == extract(before, "pci_update_current_state")
    restore = extract(after, "pci_restore_config_dword")
    restore = restore.replace("\tint ret;\n", "").replace("ret = pci_read_config_dword", "pci_read_config_dword")
    restore = restore.replace("\tif (offset == PCI_VENDOR_ID)\n\t\tpci_trace_fa608pp_read(pdev, offset, ret, val);\n", "")
    assert restore == extract(before, "pci_restore_config_dword")
    assert "TRACE_EVENT(pci_pm_config_sample," in pci_files["include/trace/events/power.h"][1]
    assert re.search(r'DisableVblankSemControl\(pDispEvo, pVblankSemControl,\s*ARRAY_LEN\(pVblankSemControl->headEntry\)\);',
                     extract(vblank, "nvEvoDisableVblankSemControl"))
    assert "DisableVblankSemControl(pDispEvo, pVblankSemControl, apiHead);" in extract(vblank, "nvEvoEnableVblankSemControl")
    assert revoke.count("FreeDeviceReference(pOpen, pOpenDev, FALSE") == 2
    assert revoke.count("FreeDeviceReference(pOpen, pOpenDev, TRUE") == 1
    assert "if (!RestoreConsole(pDevEvo))" in extract(revoke, "nvKmsResume")
    names = ("RestoreConsole", "ReleaseModesetOwnership", "FreeDeviceReference",
             "ReleaseOwnership", "nvRevokeDevice")
    functions = [extract(revoke, name) for name in names]
    functions.append(extract(vblank, "DisableVblankSemControl"))
    fixtures = [
        ("lifetime-fixture.c.in", functions),
        ("pci-fixture.c.in", [extract(after, name) for name in
                             ("pci_trace_fa608pp_read", "pci_update_current_state", "pci_restore_config_dword")]),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "check"
        for template, functions in fixtures:
            fixture = (HERE / template).read_text()
            assert fixture.count("/* SOURCE FUNCTIONS */") == 1
            fixture = fixture.replace("/* SOURCE FUNCTIONS */", "\n\n".join(functions))
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter",
                            "-x", "c", "-", "-o", exe], text=True, input=fixture, check=True)
            subprocess.run([exe], check=True)
    print("PASS: exact patch contexts, PCI access sequence and decisions, NVIDIA call sites.")


if __name__ == "__main__":
    main()
