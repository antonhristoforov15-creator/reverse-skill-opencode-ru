#!/usr/bin/env python3
"""Build the reproducible distribution archive for the OpenCode adapters."""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
import zipfile
from pathlib import Path
from typing import Optional


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reverse-skill.zip"
PACKAGE_FILES = (
    "LICENSE",
    "reverse-skill-update.ru.md",
    "reverse-skill.patch",
    ".opencode/skills/case-review/SKILL.md",
    ".opencode/skills/reverse-skill-router/SKILL.md",
)
ARCHIVE_HASH = re.compile(
    r"(SHA-256 текущего `reverse-skill\.zip`: `)[0-9a-f]{64}(`)"
)


def update_readme_hash(digest: str) -> None:
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    updated, replacements = ARCHIVE_HASH.subn(rf"\g<1>{digest}\g<2>", text)
    if replacements != 1:
        raise ValueError("README.md must contain exactly one current archive hash")
    if updated != text:
        with readme.open("w", encoding="utf-8", newline="") as stream:
            stream.write(updated)


def build() -> str:
    missing = [name for name in PACKAGE_FILES if not (ROOT / name).is_file()]
    if missing:
        raise FileNotFoundError("Missing package files: " + ", ".join(missing))

    # Validate the README before replacing the archive so a malformed or
    # hand-edited hash cannot leave the working tree with a new, unadvertised
    # artifact.
    readme = ROOT / "README.md"
    readme_text = readme.read_text(encoding="utf-8")
    if len(ARCHIVE_HASH.findall(readme_text)) != 1:
        raise ValueError("README.md must contain exactly one current archive hash")

    temporary_path: Optional[str] = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="reverse-skill-", suffix=".zip", dir=ROOT, delete=False
        ) as temporary:
            temporary_path = temporary.name

        with zipfile.ZipFile(
            temporary_path,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
        ) as archive:
            for relative_name in sorted(PACKAGE_FILES):
                info = zipfile.ZipInfo(relative_name, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, (ROOT / relative_name).read_bytes())

        os.replace(temporary_path, OUTPUT)
        temporary_path = None
    finally:
        if temporary_path:
            Path(temporary_path).unlink(missing_ok=True)

    digest = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    update_readme_hash(digest)
    return digest


if __name__ == "__main__":
    digest = build()
    print(f"Wrote {OUTPUT}")
    print(f"SHA-256: {digest}")
