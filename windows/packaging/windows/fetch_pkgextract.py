#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Fetch pkgextract for Windows (Install from PKG; github.com/paulomanrique/ps4-pkg-extractor, Unlicense):
the author's v0.0.1 build, the same source as linux/build.sh's revision."""
import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

URL = ('https://github.com/paulomanrique/ps4-pkg-extractor/releases/download/v0.0.1/'
       'pkgextract-x86_64-pc-windows-msvc.zip')
SHA256 = 'bc39f9ceaf8c6a17b5cf94a63c30dcd9931e97f43655ec7808fc9c81b81ba764'  # pkgextract.exe
TARGET = Path(__file__).resolve().parents[2] / 'out/pkgextract/pkgextract.exe'


def main():
    if not TARGET.is_file() or hashlib.sha256(TARGET.read_bytes()).hexdigest() != SHA256:
        with urllib.request.urlopen(URL, timeout=60) as reply:
            data = zipfile.ZipFile(io.BytesIO(reply.read())).read('pkgextract.exe')
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise SystemExit('pkgextract.exe is not the reviewed one')
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        TARGET.write_bytes(data)
    print('pkgextract verified:', TARGET)


if __name__ == '__main__':
    main()
