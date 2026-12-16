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

Haller reads a BIP39 seed written by hand on paper: you point the camera of the signing device at the page, and
Haller returns the words, checked against the BIP39 checksum. You still review them on the screen. Haller runs on the device, as a C library called by the
SeedSigner app.

The fork sits on the official `main` branch (commit `c4cb767`) and changes four things; Buildroot (the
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
3. **The build script.** `opt/build.sh` can build a local checkout of the app (`--app-repo=/opt/app-src`, see below).
   With `--skip-repo`, the image now includes the translations of the app, as it does for a cloned app. At the end of a Docker build, it gives the files it wrote (the image, the download and compiler
   caches, the app copy) to the owner of the repository, so that you can delete them without root rights.
4. **Dev images.** On a dev image, `docs/scripts/rsync-to-seedsigner.sh` syncs your app checkout to the device and
   keeps the compiled `libhaller.so`, which the device cannot rebuild. See `docs/dev_workflow.md`.


# Build the SeedSigner OS image with Haller

The build is the official Docker build (Debian 12 container, Buildroot 2024.11.4); see [Building](docs/building.md)
for the details and the Windows steps.

- Work: Buildroot compiles the cross toolchain, the Linux kernel and every package from source, once per board: a long
  build, which goes faster with more CPU cores.
- Disk: about 12 GB per board during the build (10 GB of them in the build container), on the partition that holds the data of Docker (usually
  `/var/lib/docker`), and about 2 GB in the repository for the downloads and the compiler caches.

```bash
git clone --recursive -b haller-2 https://github.com/haller-project/seedsigner-os.git
cd seedsigner-os
export DOCKER_DEFAULT_PLATFORM=linux/amd64   # needed on ARM hosts (Apple Silicon); no effect on x86-64
export BOARD_TYPE=pi0            # pi0, pi02w, pi2 or pi4 (table in docs/building.md)
export APP_COMMIT=25dc74732bd26f5ae287f61b15efe089741a9cb2   # seedsigner-haller with Haller-2 (2026-12-16)
SS_ARGS="--$BOARD_TYPE --app-commit-id=$APP_COMMIT" docker compose up --force-recreate --build
docker compose down              # removes the stopped container and its build files (about 10 GB)
```

The image is written to `images/seedsigner_os.<commit>.<board>.img`, and its SHA-256 is printed at the end of the
build. The name contains `APP_COMMIT` exactly as you typed it. Without `--app-commit-id`, the build takes the head of the `handwritten-seed` branch (`--app-branch=` selects
another branch).

The container runs as root. At the end of the build, it gives the files it wrote in the repository back to you. If
you stop a build before its end, some of them stay owned by root; delete them without sudo with
`docker run --rm -v "$PWD":/w debian:12 rm -rf /w/.buildroot-ccache /w/.ccache /w/.buildroot_dl /w/opt/rootfs-overlay/opt /w/opt/.translation-venv`.

**Build a local checkout of the app** (a fork, a branch you have not pushed): clone it under `opt/app-src`, which git
ignores. The container sees the `opt` directory of the repository as `/opt`.

```bash
git clone <URL or path of the app> opt/app-src
SS_ARGS="--$BOARD_TYPE --app-repo=/opt/app-src --app-commit-id=$APP_COMMIT" docker compose up --force-recreate --build
docker compose down
```

`$APP_COMMIT` must be a commit of that checkout. The submodule of the app (its translations) is still downloaded
from GitHub.

## Check the image

The Docker build keeps only the image. Two scripts check it without root rights and without a device:

- `docs/scripts/extract-rootfs.py` takes the root file system out of the image (it needs the `lz4` command).
- `docs/scripts/read-bench.py` runs the Python and the `libhaller.so` of the image on the 45 synthetic test pages
  of the app (`tests/handwriting_regression`), under `qemu-arm` in user mode. It checks that each result matches
  the result recorded in the app.

Run the commands in the same shell as the build, so that `APP_COMMIT` and `BOARD_TYPE` keep their values. They need
`readelf` (binutils), Python 3 with Pillow, and `qemu-arm` (Debian or Ubuntu package `qemu-user`). Without root
rights, run `bash app/tools/pi-zero/toolchain.sh` after cloning the app, and replace `qemu-arm` with
`~/.cache/haller-pi-toolchain/qemu/usr/bin/qemu-arm-static`. The commands decode the JPEG test pages on the host
first (`png/`), because the `pi0` image decodes two of them differently (see below).

```bash
python3 docs/scripts/extract-rootfs.py images/seedsigner_os.$APP_COMMIT.$BOARD_TYPE.img rootfs
sha256sum rootfs/opt/src/seedsigner/resources/haller/haller-2.bin rootfs/opt/src/seedsigner/helpers/haller/native/libhaller.so
readelf -A rootfs/opt/src/seedsigner/helpers/haller/native/libhaller.so | grep -E 'Tag_CPU_arch:|Tag_FP_arch'

git clone --recurse-submodules https://github.com/haller-project/seedsigner-haller app
git -C app checkout $APP_COMMIT && git -C app submodule update --init
python3 -c 'import os; from PIL import Image; d = "app/tests/handwriting_regression/images"; os.makedirs("png", exist_ok=True); [Image.open(os.path.join(d, f)).convert("L").save(f"png/{f}.png") for f in os.listdir(d) if f.endswith(".jpg")]'
export CPU=arm1176               # pi0: arm1176 (the core of the Pi Zero); pi2: cortex-a7; pi02w and pi4: max
HALLER_PNG=$PWD/png qemu-arm -cpu $CPU -L rootfs rootfs/usr/bin/python3 -s docs/scripts/read-bench.py app
```

Expected results for the Haller-2 release:

| Check | Expected |
|---|---|
| `haller-2.bin` | `a073ef30ea0abab6ac7ddbe33631238f409d203fbd1790a809cd2fb6a9d08b17` on every board |
| `libhaller.so`, `pi0` | `c44a19690808c8cf688a3bda739950f29260918f8714b347a2f4a848af0d16ab` |
| `libhaller.so` built by `tools/pi-zero/build.sh` of the app | `314d9986ad0389b0f63d49be56282ccc23953f676ce2bc7c2b2b8123cf3be548` |
| `readelf -A`, `pi0` | `Tag_CPU_arch: v6KZ` and `Tag_FP_arch: VFPv2` |
| `read-bench.py` | `45 of 45 pages read as the reference`, exit code 0 (much slower under `-cpu arm1176` than on the device) |

- `haller-2.bin` is the weights file of the app, copied unchanged.
- `libhaller.so` is built by the GCC of Buildroot (13.3) for each board, so its bytes differ from the Raspberry Pi
  Zero library that `tools/pi-zero/build.sh` of the app builds with the Raspberry Pi OS compiler. Both give the same
  results bit for bit. To compare, build that library with `mkdir -p pi && bash app/tools/pi-zero/build.sh pi/libhaller.so`, then
  rerun `read-bench.py` with `HALLER_NATIVE=$PWD/pi`: you get the same 45 results.
- `bash app/tools/pi-zero/build.sh check rootfs/opt/src/seedsigner/helpers/haller/native/libhaller.so` checks the
  architecture, the floating-point unit and the dependencies of the library. Its instruction check needs symbols
  that the image library does not contain, so it prints `not checked` for it. On `pi0`, `read-bench.py` under
  `-cpu arm1176` proves that the code runs on the Pi Zero CPU.
- Without `HALLER_PNG`, the Pillow of the image decodes the JPEG files. On `pi0`, this Pillow is built on IJG
  libjpeg 9, while the reference readings were written with libjpeg-turbo (as in the `pi02w`, `pi2` and `pi4`
  images). Two progressive JPEG pages then decode to other pixels: `s-code-clipped-height.jpg` and
  `s-code-first-letter-cut.jpg`. Haller still reads the same words and still reports
  them as verified; only intermediate data differs. The script prints `43 of 45 pages read as the reference` and exits
  with code 1: on `pi0`, this result is expected. The camera of the device gives raw frames, not JPEG files.
