<p align="center">
  <a href="https://seedsigner.com/">
    <img alt="Gitea" src="docs/img/logo.png" width="90"/>
  </a>
</p>
<h1 align="center">SeedSigner OS</h1>

<p align="center">
  <a href="https://opensource.org/licenses/MIT" title="License: MIT">
    <img src="https://img.shields.io/badge/License-MIT-blue.svg">
  </a>
  <a href="" title="Twitter">
  <img src="https://img.shields.io/twitter/follow/seedsigner?style=social">
  </a>
</p>

> [!NOTE]
> **This is the Haller fork of SeedSigner OS.** It builds microSD images of the SeedSigner app with the handwritten
> seed reader (the Haller engine): [haller-project/seedsigner-haller](https://github.com/haller-project/seedsigner-haller),
> branch `handwritten-seed`. Official SeedSigner OS: [SeedSigner/seedsigner-os](https://github.com/SeedSigner/seedsigner-os).
> See [What differs from the official SeedSigner OS](#what-differs-from-the-official-seedsigner-os) and
> [Build the SeedSigner OS image with Haller](#build-the-seedsigner-os-image-with-haller).

* [Overview](#overview)
* [Building](docs/building.md)
* [Building (without Docker)](docs/without_docker.md)
* [SeedSigner OS structure](docs/structure.md)
* [Dev workflow](docs/dev_workflow.md)
* [Customizing Buildroot](docs/customize_buildroot.md)

<br/>

JUMP STRAIGHT TO: [🔥🔥🔥🛠 Quickstart: SeedSigner Reproducible Build! 🛠🔥🔥🔥](docs/building.md)

<br/>

---

# Overview

A custom linux based operating system built to manage software running on airgapped Bitcoin signing device. SeedSigner is both the project name and [application](http://github.com/SeedSigner/seedsigner/) running on airgapped hardware. This custom operating system, like all operating systems, manages the hardware resources and provides them to the application code. It's currently designed to run on common Raspberry Pi hardware with [accessories](https://github.com/SeedSigner/seedsigner/#shopping-list). The goal of SeedSigner OS is to provide an easy, fast, and secure way to build microSD card image to securely run [SeedSigner](https://seedsigner.com) code.


## ⚙️ Under the Hood

SeedSigner OS is built using [Buildroot](https://www.buildroot.org). Buildroot is a simple, efficient and easy-to-use tool to generate embedded Linux systems through cross-compilation. SeedSigner OS does not fork Buildroot, but uses Buildroot with custom configurations to build microSD card images tailor made for running SeedSigner.


## 🛂 Security

SeedSigner OS is built to reduce the attack surface area and enable additional application functionality. The OS is an order of magnitude smaller in size than Raspberry Pi OS (which is what typically is used to run software on a Pi device). Here are a list of some security and functional advantages of using SeedSigner OS.

- Boots 100% from RAM. This means, once you see the SeedSigner splash screen, you can remove the microSD card because no disk I/O is needed after boot!
- One FAT32 partition on the microSD card
- Removes these standard Raspberry Pi OS Kernel modules:
   - Networking and Bluetooth
   - SWAP
   - I2C
   - Serial
   - USB
   - Pulse-Width Modulation (PWM)
- NO HDMI support
- NO Serial connection TTL support
- NO Software supporting any wireless or networking chips
- A single read only zImage file on the boot partition containing the entire Linux kernel and filesystem


# What differs from the official SeedSigner OS

The fork sits on the official `main` branch (commit `c4cb767`) and changes three things; Buildroot (the
`opt/buildroot` submodule), the kernel, the board configurations and every other package are the official ones.

1. **The app.** `opt/build.sh` clones [haller-project/seedsigner-haller](https://github.com/haller-project/seedsigner-haller),
   branch `handwritten-seed`, instead of `SeedSigner/seedsigner`, branch `dev`. `--app-repo`, `--app-branch` and
   `--app-commit-id` work as before, so the official app can still be built from this fork.
2. **The engine library.** The handwritten seed reader calls a C library, `libhaller.so`, through `ctypes`; it has
   no Python fallback, and the device has no compiler. A Buildroot package, `seedsigner-handwriting`
   (`opt/external-packages/seedsigner-handwriting`), cross-compiles it with the board's toolchain from the sources of
   the app checkout (`src/seedsigner/helpers/haller/native`, the app's own `Makefile`) and installs it next to them,
   in `/opt/src/seedsigner/helpers/haller/native/libhaller.so`. The package is enabled in every board configuration
   (`pi0`, `pi02w`, `pi2`, `pi4` and their `-dev` variants). The weights of the engine,
   `src/seedsigner/resources/haller/haller-2.bin`, are part of the app and need no package.
3. **Dev images.** `docs/dev_workflow.md` explains how to copy the library from `/opt/src` into a checkout under
   `/mnt/data`, and `docs/scripts/rsync-to-seedsigner.sh` leaves that copy in place.


# Build the SeedSigner OS image with Haller

The build is the official Docker build (Debian 12 container, Buildroot 2024.11.4); see [Building](docs/building.md)
for the details and the Windows steps. It needs Docker, about 15 GB of free disk per board, and takes from one to
several hours per board on a desktop machine.

```bash
git clone --recursive -b haller-2 https://github.com/haller-project/seedsigner-os.git
cd seedsigner-os
export DOCKER_DEFAULT_PLATFORM=linux/amd64
export BOARD_TYPE=pi0            # pi0, pi02w, pi2 or pi4 (table in docs/building.md)
export APP_COMMIT=<commit of seedsigner-haller to build, e.g. the commit of the Haller-2 release>
SS_ARGS="--$BOARD_TYPE --app-commit-id=$APP_COMMIT" docker compose up --force-recreate --build
```

Without `--app-commit-id`, the head of the `handwritten-seed` branch is built (`--app-branch=` selects another
branch). The image is written to `images/seedsigner_os.<commit>.<board>.img` and its SHA-256 is printed at the end
of the build.

## Check the image

The Docker build keeps only the image. `docs/scripts/extract-rootfs.py` takes the root file system out of it,
without root rights (it needs the `lz4` command); `docs/scripts/read-bench.py` then reads the synthetic pages of the
app's regression bench with the Python and the engine library of the image, under `qemu-arm` in user mode (Debian
and Ubuntu package `qemu-user`), and compares every reading with the frozen reference of the app.

```bash
python3 docs/scripts/extract-rootfs.py images/seedsigner_os.$APP_COMMIT.$BOARD_TYPE.img rootfs
sha256sum rootfs/opt/src/seedsigner/resources/haller/haller-2.bin
readelf -A rootfs/opt/src/seedsigner/helpers/haller/native/libhaller.so | grep -E 'Tag_CPU_arch:|Tag_FP_arch'

git clone --recurse-submodules https://github.com/haller-project/seedsigner-haller app
git -C app checkout $APP_COMMIT
python3 -c 'import os; from PIL import Image; d = "app/tests/handwriting_regression/images"; os.makedirs("png", exist_ok=True); [Image.open(os.path.join(d, f)).convert("L").save(f"png/{f}.png") for f in os.listdir(d) if f.endswith(".jpg")]'
HALLER_PNG=$PWD/png qemu-arm -cpu max -L rootfs rootfs/usr/bin/python3 -s docs/scripts/read-bench.py app
```

- `haller-2.bin` is the weights file of the app, copied unchanged: its SHA-256 is the one listed in the Haller-2
  release of the app.
- `libhaller.so` is built by the GCC of Buildroot (13.3), so its bytes differ from the Raspberry Pi Zero library
  built with the Raspberry Pi OS compiler by `tools/pi-zero/build.sh` of the app. The engine gives the same
  readings bit for bit on every target: on the pages decoded on the host (`HALLER_PNG`), every page must be read
  as the reference, with the library of the image as with the library of `tools/pi-zero/build.sh`
  (`HALLER_NATIVE=DIR`).
- Without `HALLER_PNG`, the JPEG files are decoded by the Pillow of the image. The `pi0` image builds Pillow on
  IJG libjpeg 9, while the reference was written with libjpeg-turbo (as in the `pi02w`, `pi2` and `pi4` images): a
  few progressive JPEG pages decode to other pixels on `pi0`, and their readings differ slightly (same words, same
  status). The camera of the device gives raw frames, not JPEG files.
