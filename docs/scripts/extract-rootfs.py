#!/usr/bin/env python3
"""
Extract the root file system of a SeedSigner OS image (.img) into a directory, without root rights and without
mounting anything.

    python3 extract-rootfs.py seedsigner_os.<commit>.<board>.img OUT_DIR

SeedSigner OS boots from RAM: the root file system is a cpio archive (newc) embedded in the kernel (Buildroot
BR2_TARGET_ROOTFS_INITRAMFS), and the kernel is a file of the FAT partition of the image. Both are compressed, with
LZ4 in the official board configurations (gzip and xz are handled too). This script looks for compressed streams in
the image, decompresses each one, looks for the compressed cpio archive inside the decompressed kernel, and writes
its directories, regular files and symbolic links into OUT_DIR (device nodes are skipped; owners are not kept). It
prints the SHA-256 of the archive it found: the SHA-256 of output/images/rootfs.cpio of the build.

Python 3.8 or later; LZ4 streams need the `lz4` command (Debian and Ubuntu package `lz4`).
"""
import hashlib
import lzma
import os
import shutil
import subprocess
import sys
import zlib

GZIP = b"\x1f\x8b\x08"
XZ = b"\xfd7zXZ\x00"
LZ4 = b"\x02\x21\x4c\x18"   # legacy LZ4 frame, used by the Linux kernel
CPIO = b"070701"


def offsets(data: bytes, magic: bytes):
    i = data.find(magic)
    while i >= 0:
        yield i
        i = data.find(magic, i + 1)


def gunzip(data: bytes, at: int) -> bytes:
    """ The gzip stream starting at `at` (the bytes after its end are ignored); b"" if it is not one. """
    d = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        out = d.decompress(data[at:])
    except zlib.error:
        return b""
    return out if d.eof else b""


def unxz(data: bytes, at: int) -> bytes:
    d = lzma.LZMADecompressor(lzma.FORMAT_XZ)
    try:
        out = d.decompress(data[at:])
    except lzma.LZMAError:
        return b""
    return out if d.eof else b""


def unlz4(data: bytes, at: int) -> bytes:
    """ The legacy LZ4 stream starting at `at`. The kernel appends data after the stream, so the `lz4` command
        reports an error at its end: the output is kept and checked by the caller. """
    run = subprocess.run(["lz4", "-dc"], input=data[at:], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return run.stdout


def find_cpio(image: bytes) -> bytes:
    # the kernel: a compressed stream of the image; the root file system: a compressed stream inside the kernel
    kinds = [(GZIP, gunzip), (XZ, unxz)]
    if shutil.which("lz4"):
        kinds.append((LZ4, unlz4))
    elif LZ4 in image:
        raise SystemExit("the image holds LZ4 streams: install the lz4 command")
    for magic, unpack in kinds:
        for at in offsets(image, magic):
            kernel = unpack(image, at)
            if len(kernel) < 1 << 20:
                continue
            if kernel.startswith(CPIO):
                return kernel
            for inner_magic, inner_unpack in kinds:
                for inner in offsets(kernel, inner_magic):
                    cpio = inner_unpack(kernel, inner)
                    if cpio.startswith(CPIO):
                        return cpio
    raise SystemExit("no root file system found in the image")


def extract(cpio: bytes, out: str) -> int:
    pos, count = 0, 0
    links = []
    while True:
        h = cpio[pos:pos + 110]
        if h[:6] != CPIO:
            raise SystemExit(f"bad cpio header at {pos}")
        field = [int(h[6 + 8 * k:14 + 8 * k], 16) for k in range(13)]
        mode, size, namesize = field[1], field[6], field[11]
        name = cpio[pos + 110:pos + 110 + namesize - 1].decode()
        pos = (pos + 110 + namesize + 3) & ~3
        body = cpio[pos:pos + size]
        pos = (pos + size + 3) & ~3
        if name == "TRAILER!!!":
            break
        rel = os.path.normpath(name).lstrip("/")
        if rel.startswith("..") or rel == ".":
            continue
        path = os.path.join(out, rel)
        kind = mode & 0o170000
        if kind == 0o040000:
            os.makedirs(path, exist_ok=True)
        elif kind == 0o100000:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(body)
            os.chmod(path, (mode & 0o777) | 0o200)
        elif kind == 0o120000:
            links.append((body.decode(), path))
        else:
            continue
        count += 1
    for target, path in links:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.lexists(path):
            os.unlink(path)
        os.symlink(target, path)
    return count


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    image, out = sys.argv[1], sys.argv[2]
    with open(image, "rb") as f:
        data = f.read()
    cpio = find_cpio(data)
    os.makedirs(out, exist_ok=True)
    n = extract(cpio, out)
    print(f"root file system: {len(cpio)} bytes, sha256 {hashlib.sha256(cpio).hexdigest()}, {n} entries -> {out}")


if __name__ == "__main__":
    main()
