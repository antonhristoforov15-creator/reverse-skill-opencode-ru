#!/usr/bin/env python3
"""Verify package metadata, archive contents and optional upstream patchability."""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath
from pathlib import PureWindowsPath
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_COMMIT = "b972ad0e90f26d8f044828f004da22a4a585da12"
ARCHIVE = ROOT / "reverse-skill.zip"
PACKAGE_FILES = (
    "LICENSE",
    "reverse-skill-update.ru.md",
    "reverse-skill.patch",
    ".opencode/skills/case-review/SKILL.md",
    ".opencode/skills/reverse-skill-router/SKILL.md",
)
SKILL_METADATA = {
    ".opencode/skills/case-review/SKILL.md": "case-review",
    ".opencode/skills/reverse-skill-router/SKILL.md": "reverse-skill-router",
}
MARKDOWN_LINK = re.compile(
    r"!?\[[^\]]*\]\(\s*(?:<([^>]+)>|([^\s)]+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)
URI_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


class VerificationError(Exception):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_utf8(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise VerificationError(f"{path.relative_to(ROOT)} is not valid UTF-8") from exc


def verify_files() -> None:
    missing = [name for name in PACKAGE_FILES if not (ROOT / name).is_file()]
    if missing:
        raise VerificationError("missing package files: " + ", ".join(missing))


def verify_skill_metadata() -> None:
    for relative_name, expected_name in SKILL_METADATA.items():
        text = read_utf8(ROOT / relative_name)
        if not text.startswith("---\n"):
            raise VerificationError(f"{relative_name} has no YAML frontmatter")
        frontmatter_end = text.find("\n---\n", 4)
        if frontmatter_end == -1:
            raise VerificationError(f"{relative_name} has an unterminated frontmatter block")
        frontmatter = text[4:frontmatter_end]
        name_match = re.search(r"^name:\s*(\S+)\s*$", frontmatter, re.MULTILINE)
        description_match = re.search(r"^description:\s*.+$", frontmatter, re.MULTILINE)
        license_match = re.search(r"^license:\s*MIT\s*$", frontmatter, re.MULTILINE)
        if not name_match or name_match.group(1) != expected_name:
            raise VerificationError(f"{relative_name} has an unexpected skill name")
        if not description_match:
            raise VerificationError(f"{relative_name} has no description")
        if not license_match:
            raise VerificationError(f"{relative_name} has no MIT license field")


def verify_documents() -> None:
    readme = read_utf8(ROOT / "README.md")
    update = read_utf8(ROOT / "reverse-skill-update.ru.md")
    for document_name, document in (("README.md", readme), ("reverse-skill-update.ru.md", update)):
        if UPSTREAM_COMMIT not in document:
            raise VerificationError(f"{document_name} does not pin the upstream revision")
    if "scripts/verify_package.py" not in readme:
        raise VerificationError("README.md does not document the package verifier")
    for document_name, document in (("README.md", readme), ("reverse-skill-update.ru.md", update)):
        for angle_target, plain_target in MARKDOWN_LINK.findall(document):
            target = unquote(angle_target or plain_target)
            target = target.split("#", 1)[0].split("?", 1)[0].strip()
            if not target or target.startswith("#") or URI_SCHEME.match(target):
                continue
            linked_path = (ROOT / target).resolve()
            try:
                linked_path.relative_to(ROOT)
            except ValueError as exc:
                raise VerificationError(
                    f"{document_name} points outside the repository: {target}"
                ) from exc
            if not linked_path.is_file():
                raise VerificationError(f"{document_name} points to a missing file: {target}")
    expected_hash = re.search(
        r"SHA-256 текущего `reverse-skill\.zip`: `([0-9a-f]{64})`", readme
    )
    if not expected_hash:
        raise VerificationError("README.md has no current archive SHA-256")
    actual_hash = sha256(ARCHIVE)
    if expected_hash.group(1) != actual_hash:
        raise VerificationError(
            "README.md archive hash does not match reverse-skill.zip "
            f"(expected {expected_hash.group(1)}, actual {actual_hash})"
        )


def verify_archive() -> None:
    expected_names = set(PACKAGE_FILES)
    try:
        with zipfile.ZipFile(ARCHIVE) as archive:
            names = [entry.filename for entry in archive.infolist()]
            if len(names) != len(set(names)):
                raise VerificationError("reverse-skill.zip contains duplicate entries")
            for name in names:
                posix_path = PurePosixPath(name)
                windows_path = PureWindowsPath(name.replace("/", "\\"))
                if (
                    not name
                    or posix_path.is_absolute()
                    or windows_path.is_absolute()
                    or windows_path.root
                    or windows_path.drive
                    or ".." in posix_path.parts
                    or ".." in windows_path.parts
                ):
                    raise VerificationError(f"reverse-skill.zip contains an unsafe path: {name}")
            if set(names) != expected_names:
                missing = sorted(expected_names - set(names))
                unexpected = sorted(set(names) - expected_names)
                details = []
                if missing:
                    details.append("missing=" + ",".join(missing))
                if unexpected:
                    details.append("unexpected=" + ",".join(unexpected))
                raise VerificationError("reverse-skill.zip file list mismatch: " + "; ".join(details))
            for name in PACKAGE_FILES:
                archived = archive.read(name)
                source = (ROOT / name).read_bytes()
                if archived != source:
                    raise VerificationError(f"reverse-skill.zip entry differs from {name}")
    except zipfile.BadZipFile as exc:
        raise VerificationError("reverse-skill.zip is not a valid ZIP archive") from exc


def verify_source(source: Path) -> None:
    source = source.resolve()
    if not source.is_dir():
        raise VerificationError(f"upstream source directory does not exist: {source}")
    head = subprocess.run(
        ["git", "-C", str(source), "rev-parse", "--verify", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if head.returncode != 0:
        raise VerificationError(f"cannot read upstream HEAD: {head.stderr.strip()}")
    actual_head = head.stdout.strip()
    if actual_head != UPSTREAM_COMMIT:
        raise VerificationError(
            f"upstream HEAD is {actual_head}; expected {UPSTREAM_COMMIT}"
        )
    status = subprocess.run(
        ["git", "-C", str(source), "status", "--porcelain=v1", "--untracked-files=all"],
        capture_output=True,
        text=True,
        check=False,
    )
    if status.returncode != 0:
        raise VerificationError(f"cannot inspect upstream worktree: {status.stderr.strip()}")
    if status.stdout:
        raise VerificationError(
            "upstream source is not clean; commit or remove working-tree changes before "
            "applying the patch"
        )
    check = subprocess.run(
        ["git", "-C", str(source), "apply", "--check", str(ROOT / "reverse-skill.patch")],
        capture_output=True,
        text=True,
        check=False,
    )
    if check.returncode != 0:
        detail = (check.stderr or check.stdout).strip()
        raise VerificationError(f"patch does not apply cleanly: {detail}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        help="optional clean upstream checkout to use for git apply --check",
    )
    args = parser.parse_args()

    try:
        verify_files()
        verify_skill_metadata()
        verify_documents()
        verify_archive()
        if args.source:
            verify_source(args.source)
    except (OSError, VerificationError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    print("PASS: package files, skill metadata, documentation and ZIP are consistent")
    if args.source:
        print(f"PASS: patch applies cleanly to {args.source.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
