#!/usr/bin/env python3
"""Build the distributable ZIP and update its SHA-256 in README.md."""

from __future__ import annotations

import sys
import tempfile
import zipfile
from pathlib import Path

if __package__:
    from . import package_spec as spec
else:
    import package_spec as spec


def build() -> str:
    readme, previous = spec.verify_sources()
    # Stage on the same filesystem so each replacement is atomic.
    with tempfile.TemporaryDirectory(dir=spec.ROOT, prefix=".release-") as directory:
        staging = Path(directory)
        output = staging / spec.ARCHIVE.name
        with zipfile.ZipFile(output, "w") as archive:
            for name in sorted(spec.PACKAGE_FILES):
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                # zlib and zlib-ng produce different DEFLATE streams for the same files.
                archive.writestr(info, (spec.ROOT / name).read_bytes(), compress_type=zipfile.ZIP_STORED)

        digest = spec.sha256(output)
        if digest == previous.group(1):
            if not spec.ARCHIVE.is_file() or spec.sha256(spec.ARCHIVE) != digest:
                output.replace(spec.ARCHIVE)
            return digest

        start, end = previous.span(1)
        updated = staging / spec.README.name
        updated.write_bytes((readme[:start] + digest + readme[end:]).encode("utf-8"))
        backup = staging / "README.previous"
        backup.write_bytes(spec.README.read_bytes())
        updated.replace(spec.README)
        try:
            output.replace(spec.ARCHIVE)
        except OSError:
            backup.replace(spec.README)
            raise
    return digest


if __name__ == "__main__":
    try:
        digest = build()
    except (OSError, spec.VerificationError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"{spec.ARCHIVE}\nSHA-256: {digest}")
