"""Source checks shared by the release builder and the offline verifier."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "reverse-skill.zip"
README = ROOT / "README.md"
UPSTREAM_COMMIT = "b972ad0e90f26d8f044828f004da22a4a585da12"
SKILLS = ("case-review", "reverse-skill-router")
CASE_REVIEW = ".opencode/skills/case-review"
EXAMPLE = f"{CASE_REVIEW}/example"
# Explicit manifest: never include local work or extra files from a case directory.
PACKAGE_FILES = (
    "LICENSE",
    "reverse-skill-update.ru.md",
    "reverse-skill.patch",
    *(f".opencode/skills/{name}/SKILL.md" for name in SKILLS),
    f"{CASE_REVIEW}/.gitattributes",
    f"{CASE_REVIEW}/scripts/review_case.py",
    f"{EXAMPLE}/scope.md",
    f"{EXAMPLE}/timeline.md",
    f"{EXAMPLE}/workitems.md",
    f"{EXAMPLE}/evidence/E-001.md",
    f"{EXAMPLE}/evidence/startup.txt",
    f"{EXAMPLE}/report/version.md",
    "docs/evidence-graph.svg",
    "docs/supersession-chain.svg",
    "docs/package-architecture.svg",
)
ARCHIVE_HASH = re.compile(r"SHA-256 текущего `reverse-skill\.zip`: `([0-9a-f]{64})`")
MARKDOWN_LINK = re.compile(
    r"!?\[[^\]]*\]\(\s*(?:<([^>]+)>|([^\s)]+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)


class VerificationError(Exception):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_skill(name: str, text: str) -> None:
    """This package uses three plain, single-line YAML strings, not arbitrary YAML."""
    header, separator, body = text.partition("\n---\n")
    if not header.startswith("---\n") or not separator:
        raise VerificationError(f"{name}: missing or incomplete frontmatter")
    if not body.strip():
        raise VerificationError(f"{name}: empty body")

    fields = {}
    for line in header.splitlines()[1:]:
        key, delimiter, value = line.partition(": ")
        if not delimiter or key not in {"name", "description", "license"}:
            raise VerificationError(f"{name}: expected a single name, description or license field per line")
        if key in fields:
            raise VerificationError(f"{name}: duplicate {key} field")
        fields[key] = value.strip()

    if fields.get("name") != Path(name).parent.name:
        raise VerificationError(f"{name}: skill name must match its directory")
    if fields.get("license") != "MIT":
        raise VerificationError(f"{name}: expected MIT license field")
    description = fields.get("description", "")
    if (
        not 1 <= len(description) <= 1024
        or not description[0].isalpha()
        or description.lower() in {"null", "true", "false", "on", "off", "yes", "no"}
        or re.search(r":(?:\s|$)|\s#|[\x00-\x1f]", description)
    ):
        raise VerificationError(f"{name}: expected a plain text description of 1–1024 characters")


def verify_links(name: str, text: str) -> None:
    for angle, plain in MARKDOWN_LINK.findall(text):
        target = unquote(re.split(r"[?#]", angle or plain, maxsplit=1)[0]).strip()
        if not target or re.match(r"^(?:https?://|mailto:)", target, re.IGNORECASE):
            continue
        path = (ROOT / name).parent / target
        try:
            relative = path.resolve().relative_to(ROOT).as_posix()
        except (ValueError, RuntimeError, OSError) as exc:
            raise VerificationError(f"{name}: link outside the repository: {target}") from exc
        if not path.is_file():
            raise VerificationError(f"{name}: link to missing file: {target}")
        if name in PACKAGE_FILES and relative not in PACKAGE_FILES:
            raise VerificationError(f"{name}: link target not packaged: {target}")


def verify_sources() -> tuple[str, re.Match]:
    """Check the inputs before publishing a ZIP; return the unique digest location."""
    for name in (*PACKAGE_FILES, "README.md", "SECURITY.md"):
        path = ROOT / name
        if not path.is_file() or path.resolve() != path:
            raise VerificationError(f"missing or linked source file: {name}")
        if path.suffix != ".md":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise VerificationError(f"{name} is not valid UTF-8") from exc
        if path.name == "SKILL.md":
            verify_skill(name, text)
        if name in {"README.md", "reverse-skill-update.ru.md"} and UPSTREAM_COMMIT not in text:
            raise VerificationError(f"{name} does not pin the upstream revision")
        verify_links(name, text)

    readme = README.read_text(encoding="utf-8")
    if "scripts/verify_package.py" not in readme:
        raise VerificationError("README.md does not document the package verifier")
    hashes = list(ARCHIVE_HASH.finditer(readme))
    if len(hashes) != 1:
        raise VerificationError("README.md must contain exactly one current archive hash")
    return readme, hashes[0]
