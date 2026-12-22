#!/usr/bin/env python3
"""Verify the project files, release ZIP and optional clean upstream checkout."""

from __future__ import annotations

import argparse
import stat
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path, PureWindowsPath

if __package__:
    from . import package_spec as spec
else:
    import package_spec as spec


def verify_archive() -> None:
    expected = set(spec.PACKAGE_FILES)
    with zipfile.ZipFile(spec.ARCHIVE) as archive:
        names = set()
        for info in archive.infolist():
            name = info.filename
            path = PureWindowsPath(name)
            if not name or name != info.orig_filename or path.anchor or ".." in path.parts:
                raise spec.VerificationError(f"unsafe path in ZIP: {name}")
            if name in names:
                raise spec.VerificationError(f"duplicate entries in ZIP: {name}")
            names.add(name)
            if info.create_system == 3 and stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG):
                raise spec.VerificationError(f"not a regular file in ZIP: {name}")
            if info.flag_bits & 1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise spec.VerificationError(f"unsupported ZIP entry: {name}")

        if names != expected:
            missing = sorted(expected - names)
            extra = sorted(names - expected)
            raise spec.VerificationError(f"ZIP file list mismatch: missing={missing}, unexpected={extra}")
        for name in spec.PACKAGE_FILES:
            source = (spec.ROOT / name).read_bytes()
            if archive.getinfo(name).file_size != len(source) or archive.read(name) != source:
                raise spec.VerificationError(f"ZIP entry differs from {name}")


def verify_source(source: Path) -> None:
    source = source.resolve()
    if not source.is_dir():
        raise spec.VerificationError(f"upstream directory does not exist: {source}")

    def git(*args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(source), *args], capture_output=True, encoding="utf-8", errors="replace"
        )
        if result.returncode:
            detail = (result.stderr or result.stdout).strip()
            raise spec.VerificationError(f"git {args[0]} failed: {detail}")
        return result.stdout.strip()

    # git apply skips files outside the working subdirectory, even with --check.
    if git("rev-parse", "--show-prefix"):
        raise spec.VerificationError("--source must be the upstream checkout root")
    head = git("rev-parse", "--verify", "HEAD")
    if head != spec.UPSTREAM_COMMIT:
        raise spec.VerificationError(f"upstream HEAD is {head}; expected {spec.UPSTREAM_COMMIT}")
    if git("status", "--porcelain=v1", "--untracked-files=all"):
        raise spec.VerificationError("upstream source is not clean; use a separate checkout")
    git("apply", "--check", str(spec.ROOT / "reverse-skill.patch"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="check the patch against this clean upstream root")
    args = parser.parse_args()
    try:
        _, expected = spec.verify_sources()
        actual = spec.sha256(spec.ARCHIVE)
        if actual != expected.group(1):
            raise spec.VerificationError(
                f"README.md archive hash mismatch: expected {expected.group(1)}, actual {actual}"
            )
        verify_archive()
        if args.source:
            verify_source(args.source)
    except (OSError, spec.VerificationError, zipfile.BadZipFile, zlib.error, NotImplementedError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    print(f"PASS: verified skills, links and {len(spec.PACKAGE_FILES)} ZIP entries; SHA-256: {actual}")
    if args.source:
        print(f"PASS: patch applies cleanly to {args.source.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
