"""Black-box tests for the package verification script.

The tests invoke the same command a package consumer would run and make all
mutations in temporary copies, so the checkout under test is never modified.
"""

from __future__ import annotations

import os
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Optional


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_UPSTREAM = "b972ad0e90f26d8f044828f004da22a4a585da12"


class PackageVerifierTests(unittest.TestCase):
    """Exercise the verifier through its command-line entry point."""

    def copy_package(self) -> Path:
        temporary = Path(tempfile.mkdtemp(prefix="verify-package-"))
        self.addCleanup(shutil.rmtree, temporary, ignore_errors=True)
        package = temporary / "package"
        shutil.copytree(ROOT, package, ignore=shutil.ignore_patterns(".git"))
        return package

    @staticmethod
    def run_verifier(package: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(package / "scripts" / "verify_package.py"), *arguments],
            cwd=package,
            capture_output=True,
            text=True,
            check=False,
        )

    @staticmethod
    def output(result: subprocess.CompletedProcess[str]) -> str:
        return f"{result.stdout}\n{result.stderr}"

    def test_clean_package_passes(self) -> None:
        package = self.copy_package()

        result = self.run_verifier(package)

        self.assertEqual(result.returncode, 0, self.output(result))
        self.assertIn("PASS:", result.stdout)

    def test_tampered_readme_archive_hash_fails(self) -> None:
        package = self.copy_package()
        readme = package / "README.md"
        text = readme.read_text(encoding="utf-8")
        tampered, replacements = re.subn(
            r"(SHA-256 текущего `reverse-skill\.zip`: `)[0-9a-f]{64}(`)",
            r"\g<1>0000000000000000000000000000000000000000000000000000000000000000\g<2>",
            text,
            count=1,
        )
        self.assertEqual(replacements, 1, "the clean README must contain its archive hash")
        readme.write_text(tampered, encoding="utf-8")

        result = self.run_verifier(package)

        self.assertNotEqual(result.returncode, 0, self.output(result))
        self.assertIn("archive hash", self.output(result).lower())

    def test_missing_local_markdown_link_fails(self) -> None:
        package = self.copy_package()
        readme = package / "README.md"
        with readme.open("a", encoding="utf-8") as stream:
            stream.write("\n[missing fixture](./does-not-exist.md)\n")

        result = self.run_verifier(package)

        self.assertNotEqual(result.returncode, 0, self.output(result))
        self.assertIn("missing file", self.output(result).lower())

    def test_invalid_skill_metadata_fails(self) -> None:
        package = self.copy_package()
        skill = package / ".opencode" / "skills" / "case-review" / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        tampered = text.replace("license: MIT", "license: Apache-2.0", 1)
        self.assertNotEqual(tampered, text, "the fixture must change skill metadata")
        skill.write_text(tampered, encoding="utf-8")

        result = self.run_verifier(package)

        self.assertNotEqual(result.returncode, 0, self.output(result))
        self.assertIn("MIT license", self.output(result))

    def test_unsafe_or_unexpected_zip_entry_fails(self) -> None:
        unsafe_entries = (
            "unexpected.txt",
            "../escape.txt",
            r"..\escape.txt",
            r"foo\..\escape.txt",
            r"C:\escape.txt",
            r"\server\share\escape.txt",
            r"\\server\share\escape.txt",
            "/absolute.txt",
            r"\absolute.txt",
        )
        for entry_name in unsafe_entries:
            with self.subTest(entry_name=entry_name):
                package = self.copy_package()
                archive_path = package / "reverse-skill.zip"
                with zipfile.ZipFile(archive_path, mode="a") as archive:
                    archive.writestr(entry_name, b"fixture")
                readme = package / "README.md"
                text = readme.read_text(encoding="utf-8")
                digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
                updated, replacements = re.subn(
                    r"(SHA-256 текущего `reverse-skill\.zip`: `)[0-9a-f]{64}(`)",
                    rf"\g<1>{digest}\g<2>",
                    text,
                    count=1,
                )
                self.assertEqual(replacements, 1)
                readme.write_text(updated, encoding="utf-8")

                result = self.run_verifier(package)

                self.assertNotEqual(result.returncode, 0, self.output(result))
                self.assertRegex(
                    self.output(result).lower(), r"(unsafe path|file list mismatch)"
                )

    def test_source_option_against_available_clean_checkout(self) -> None:
        source = self.find_clean_upstream_checkout()
        if source is None:
            self.skipTest("no local checkout at the pinned upstream revision")
        package = self.copy_package()

        result = self.run_verifier(package, "--source", str(source))

        self.assertEqual(result.returncode, 0, self.output(result))
        self.assertIn("patch applies cleanly", result.stdout)

    @staticmethod
    def find_clean_upstream_checkout() -> Optional[Path]:
        candidates = []
        configured = os.environ.get("REVERSE_SKILL_UPSTREAM")
        if configured:
            candidates.append(Path(configured))
        candidates.extend(
            (
                ROOT.parent / "reverse-skill",
                ROOT.parent / "reverse-skill-upstream",
            )
        )
        for candidate in candidates:
            if not candidate.is_dir():
                continue
            revision = subprocess.run(
                ["git", "-C", str(candidate), "rev-parse", "--verify", "HEAD"],
                capture_output=True,
                text=True,
                check=False,
            )
            if revision.returncode == 0 and revision.stdout.strip() == EXPECTED_UPSTREAM:
                return candidate.resolve()
        return None


if __name__ == "__main__":
    unittest.main()
