"""Run the patched ownership code and the original finalizer with userspace mocks."""
import argparse
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent
review = runpy.run_path(str(here.parent / "verify.py"))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("nvidia", type=Path, help="Unmodified NVIDIA 620.73.04 source")
base = parser.parse_args().nvidia
src = "src/nvidia-modeset/src/"
_, patched = review["read_diff"](base, "nvidia-revoke-lifetime.patch")[src + "nvkms.c"]
_, vblank = review["read_diff"](base, "nvidia-vblank-unwind.patch")[src + "nvkms-vblank-sem-control.c"]
original = (base / (src + "nvkms-evo.c")).read_text()
names = ("RestoreConsole", "ReleaseModesetOwnership", "FreeDeviceReference",
         "ReleaseOwnership", "nvRevokeDevice")
functions = [review["extract"](original, "nvFreeDevEvo")]
functions.extend(review["extract"](patched, name) for name in names)
functions.append(review["extract"](vblank, "DisableVblankSemControl"))
source = (here / "fixture.c.in").read_text().replace("/* SOURCE FUNCTIONS */", "\n\n".join(functions))
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "check"
    subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                    "-Wno-unused-parameter", "-x", "c", "-", "-o", str(exe)],
                   input=source, text=True, check=True)
    subprocess.run([exe], check=True)
