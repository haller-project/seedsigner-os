"""
Read the synthetic pages of the regression bench of the app with the Python and the engine library of a
SeedSigner OS image, under qemu user mode (no root rights, no device):

    qemu-arm -cpu CPU -L ROOTFS ROOTFS/usr/bin/python3 -s read-bench.py APP [N]

CPU: the core of the board (arm1176 for pi0, cortex-a7 for pi2, max for pi02w and pi4).
ROOTFS: the root file system of the image (extract-rootfs.py); APP: a checkout of the app at the commit of the
image (its tests/ directory); N: the number of pages (all by default). Each reading is compared with
tests/haller_internal/haller_reference.json of the app, with the signature of test_frozen_reference
(tests/haller_internal/test_regression.py).

HALLER_NATIVE=DIR  load DIR/libhaller.so instead of the library of the image
HALLER_PNG=DIR     read DIR/<page>.jpg.png instead of the JPEG file: pixels decoded on another system, to set the
                   JPEG decoder of the image aside (the Pillow of the image is built on IJG libjpeg 9, the reference
                   on libjpeg-turbo; progressive JPEG files may decode to other pixels)
"""
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(sys.prefix), "opt", "src"))   # the root of the image (qemu -L)
from PIL import Image  # noqa: E402
from seedsigner.helpers import haller  # noqa: E402
from seedsigner.helpers.haller import _native  # noqa: E402

APP = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else None
BENCH = os.path.join(APP, "tests", "handwriting_regression")
CASES = [c for c in json.load(open(os.path.join(BENCH, "cases.json")))["cases"] if c["state"] != "retired"]
REFERENCE = json.load(open(os.path.join(APP, "tests", "haller_internal", "haller_reference.json")))
if os.environ.get("HALLER_NATIVE"):
    _native.NATIVE = os.environ["HALLER_NATIVE"]


def digest(data):
    return hashlib.sha256(data).hexdigest()[:16]


def photo(case):
    png = os.path.join(os.environ.get("HALLER_PNG", "/nonexistent"), os.path.basename(case["image"]) + ".png")
    p = Image.open(png if os.path.exists(png) else os.path.join(BENCH, case["image"])).convert("L")
    return p.rotate(case["rotation"], expand=True) if case.get("rotation") else p


def signature(reading):
    out = dict(status=reading.status.name, words=" ".join(reading.words), result=digest(reading._result),
               images=digest(b"".join(i.tobytes() + str(i.size).encode() for i in reading.images)))
    if reading.words:
        out["choices"] = digest(repr([reading.choices(k) for k in range(len(reading.words))]).encode())
        out["confirm"] = digest(reading.confirm(0, reading.words[0])._result)
        other = [w for w, _ in reading.choices(0) if w != reading.words[0]]
        if other:
            out["correct"] = digest(reading.confirm(0, other[0])._result)
    return out


library = os.path.join(_native.NATIVE, "libhaller.so")
print("engine library:", library, hashlib.sha256(open(library, "rb").read()).hexdigest(), flush=True)
pages = sorted({c["image"]: c for c in CASES}.values(), key=lambda c: c["image"])[:N]
same = 0
for case in pages:
    name = os.path.basename(case["image"])
    start = time.time()
    found = signature(haller.read(photo(case)))
    same += found == REFERENCE.get(name)
    print(f"{'same' if found == REFERENCE.get(name) else 'DIFFERS'} {name} {found['status']} "
          f"{time.time() - start:.1f} s", flush=True)
print(f"{same} of {len(pages)} pages read as the reference")
sys.exit(same != len(pages))
