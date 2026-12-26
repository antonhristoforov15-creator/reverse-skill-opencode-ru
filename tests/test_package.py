"""Black-box tests for the package verification script.

The tests invoke the same command a package consumer would run and make all
mutations in temporary copies, so the checkout under test is never modified.
"""

from __future__ import annotations

import hashlib
import json
import os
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
SKILL = Path(".opencode/skills/case-review/SKILL.md")
CASE = SKILL.parent / "example"
VALIDATOR = SKILL.parent / "scripts/review_case.py"


class PackageVerifierTests(unittest.TestCase):
    """Exercise the verifier through its command-line entry point."""

    def copy_package(self) -> Path:
        temporary = Path(tempfile.mkdtemp(prefix="verify-package-"))
        self.addCleanup(shutil.rmtree, temporary, ignore_errors=True)
        package = temporary / "test package"
        for directory in ("scripts", ".opencode/skills", "docs"):
            shutil.copytree(ROOT / directory, package / directory)
        for name in ("LICENSE", "README.md", "SECURITY.md", "reverse-skill.zip",
                     "reverse-skill.patch", "reverse-skill-update.ru.md"):
            shutil.copy2(ROOT / name, package / name)
        return package

    @staticmethod
    def run_script(package: Path, script: str, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(package / "scripts" / script), *arguments],
            cwd=package.parent,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )

    def run_verifier(self, package: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return self.run_script(package, "verify_package.py", *arguments)

    @staticmethod
    def release(package: Path) -> tuple[bytes, bytes]:
        return (package / "README.md").read_bytes(), (package / "reverse-skill.zip").read_bytes()

    def set_digest(self, package: Path, digest: str) -> None:
        readme = package / "README.md"
        text, count = re.subn(r"(?<=`reverse-skill\.zip`: `)[0-9a-f]{64}(?=`)", digest,
                              readme.read_text(encoding="utf-8"))
        self.assertEqual(count, 1)
        readme.write_bytes(text.encode("utf-8"))

    def refresh_digest(self, package: Path) -> None:
        self.set_digest(package, hashlib.sha256((package / "reverse-skill.zip").read_bytes()).hexdigest())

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
        self.set_digest(package, "0" * 64)

        result = self.run_verifier(package)

        self.assertNotEqual(result.returncode, 0, self.output(result))
        self.assertIn("archive hash", self.output(result).lower())

    def test_ambiguous_readme_cannot_be_built_or_verified(self) -> None:
        package = self.copy_package()
        readme = package / "README.md"
        readme.write_bytes(readme.read_bytes() * 2)
        before = self.release(package)
        for script in ("verify_package.py", "build_package.py"):
            result = self.run_script(package, script)
            self.assertEqual(result.returncode, 1, self.output(result))
            self.assertIn("archive hash", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(self.release(package), before)

    def test_build_rejects_unusable_skills_without_replacing_release(self) -> None:
        package = self.copy_package()
        before = self.release(package)
        skill = package / SKILL
        original = skill.read_text(encoding="utf-8")
        description = next(line for line in original.splitlines() if line.startswith("description:"))
        for bad in ("description:   ", "description: # no value", "description: false",
                    "description: text: invalid", "description: " + "я" * 1025,
                    description + "\nname: different-id", description + "\ndescription: duplicate"):
            with self.subTest(field=bad[:28]):
                skill.write_text(original.replace(description, bad), encoding="utf-8")
                result = self.run_script(package, "build_package.py")
                self.assertEqual(result.returncode, 1, self.output(result))
                self.assertIn("SKILL.md", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(self.release(package), before)

    def test_verify_rejects_empty_skill_body_before_zip_comparison(self) -> None:
        package = self.copy_package()
        skill = package / SKILL
        metadata, end, _ = skill.read_bytes().partition(b"\n---\n")
        skill.write_bytes(metadata + end + b"  \n")
        result = self.run_verifier(package)
        self.assertEqual(result.returncode, 1)
        self.assertIn("empty body", result.stderr)

    def test_rebuild_updates_hash_and_produces_identical_bytes(self) -> None:
        package = self.copy_package()
        before = self.release(package)
        skill = package / SKILL
        skill.write_bytes(skill.read_bytes() + "\nПример.\n".encode())
        for attempt in range(2):
            result = self.run_script(package, "build_package.py")
            self.assertEqual(result.returncode, 0, self.output(result))
            readme, archive = self.release(package)
            self.assertIn(hashlib.sha256(archive).hexdigest().encode(), readme)
            if attempt == 0:
                self.assertNotEqual(archive, before[1])
                first = (readme, archive)
                (package / "reverse-skill.zip").unlink()
            else:
                self.assertEqual((readme, archive), first)
        result = self.run_verifier(package)
        self.assertEqual(result.returncode, 0, self.output(result))

    def test_clean_build_reproduces_committed_archive(self) -> None:
        package = self.copy_package()
        readme, released = self.release(package)
        (package / "reverse-skill.zip").unlink()
        result = self.run_script(package, "build_package.py")
        self.assertEqual(result.returncode, 0, self.output(result))
        rebuilt_readme, rebuilt = self.release(package)
        self.assertEqual(hashlib.sha256(rebuilt).hexdigest(), hashlib.sha256(released).hexdigest())
        self.assertEqual(rebuilt_readme, readme)

    def extract_release(self) -> Path:
        temporary = tempfile.TemporaryDirectory(prefix="проект с пробелами ")
        self.addCleanup(temporary.cleanup)
        with zipfile.ZipFile(ROOT / "reverse-skill.zip") as archive:
            archive.extractall(temporary.name)
        return Path(temporary.name)

    def review(self, project: Path, exit_code: int, *flags: str) -> dict:
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-X", "utf8", str(VALIDATOR), str(CASE),
             "--format", "json", *flags],
            cwd=project, capture_output=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, exit_code, self.output(result))
        return json.loads(result.stdout)

    def test_shipped_example_runs_offline_and_detects_a_changed_log(self) -> None:
        project = self.extract_release()
        case = project / CASE
        before = {p: p.read_bytes() for p in case.rglob("*") if p.is_file()}
        report = self.review(project, 0, "--strict", "--verify-hashes")
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["issues"], [])
        for key in ("evidence", "findings", "paths", "workitems", "timeline_events"):
            self.assertEqual(report["summary"][key], 1, key)
        self.assertEqual({p: p.read_bytes() for p in case.rglob("*") if p.is_file()}, before)
        self.assertIn("- status: candidate", (case / "report/version.md").read_text(encoding="utf-8"))

        (case / "evidence/startup.txt").write_bytes(b"version=9.9.9\n")
        self.assertEqual(self.review(project, 0, "--strict")["status"], "PASS")
        changed = self.review(project, 1, "--verify-hashes")
        self.assertEqual(changed["status"], "FAIL")
        self.assertEqual([item["code"] for item in changed["issues"]], ["artifact.hash_mismatch"])

    def test_missing_report_fails_only_in_strict_mode(self) -> None:
        project = self.extract_release()
        (project / CASE / "report/version.md").unlink()
        for code, status, flags in ((0, "WARN", ()), (1, "FAIL", ("--strict",))):
            with self.subTest(status=status):
                result = self.review(project, code, *flags)
                self.assertEqual(result["status"], status)
                self.assertEqual([item["code"] for item in result["issues"]], ["report.missing"])

    def test_validation_cannot_rely_only_on_replaced_evidence(self) -> None:
        project = self.extract_release()
        case = project / CASE
        report = case / "report/version.md"
        text = report.read_text(encoding="utf-8").replace("status: candidate", "status: validated")
        report.write_text(text.replace("confidence: low", "confidence: high"), encoding="utf-8")
        self.assertEqual(self.review(project, 0)["status"], "PASS")
        record = (case / "evidence/E-001.md").read_text(encoding="utf-8")
        correction = record.replace("### E-001", "### E-002").replace("supersedes: none", "supersedes: E-001")
        (case / "evidence/E-002.md").write_text(correction, encoding="utf-8")
        result = self.review(project, 1)
        self.assertIn("finding.superseded_evidence", {item["code"] for item in result["issues"]})

    def test_missing_local_markdown_link_fails(self) -> None:
        package = self.copy_package()
        readme = package / "README.md"
        with readme.open("a", encoding="utf-8") as stream:
            stream.write("\n[missing fixture](./does-not-exist.md)\n")

        result = self.run_verifier(package)

        self.assertNotEqual(result.returncode, 0, self.output(result))
        self.assertIn("missing file", self.output(result).lower())

    def test_archive_links_must_work_after_extraction(self) -> None:
        package = self.copy_package()
        skill = package / SKILL
        with skill.open("a", encoding="utf-8") as stream:
            stream.write("\n[local source only](../../../README.md#intro)\n")
        result = self.run_verifier(package)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not packaged", result.stderr)

    def test_skill_links_resolve_from_the_skill_directory(self) -> None:
        package = self.copy_package()
        with (package / SKILL).open("a", encoding="utf-8") as stream:
            stream.write("\n[report](example/report/version.md#f-001)\n")
        result = self.run_script(package, "build_package.py")
        self.assertEqual(result.returncode, 0, self.output(result))
        with (package / SKILL).open("a", encoding="utf-8") as stream:
            stream.write("\n[missing](example/missing%20file.md)\n")
        result = self.run_verifier(package)
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing file.md", result.stderr)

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
                self.refresh_digest(package)

                result = self.run_verifier(package)

                self.assertNotEqual(result.returncode, 0, self.output(result))
                self.assertRegex(
                    self.output(result).lower(), r"(unsafe path|file list mismatch)"
                )

    def test_zip_link_rejected_even_when_name_and_content_match(self) -> None:
        package = self.copy_package()
        archive_path = package / "reverse-skill.zip"
        with zipfile.ZipFile(archive_path) as original:
            files = [(info, original.read(info)) for info in original.infolist()]
        with zipfile.ZipFile(archive_path, mode="w") as archive:
            for info, data in files:
                if info.filename == "LICENSE":
                    info.create_system = 3
                    info.external_attr = 0o120777 << 16
                archive.writestr(info, data)
        self.refresh_digest(package)
        result = self.run_verifier(package)
        self.assertEqual(result.returncode, 1)
        self.assertIn("LICENSE", result.stderr)

    def test_source_option_against_available_clean_checkout(self) -> None:
        source = self.find_clean_upstream_checkout()
        if source is None:
            self.skipTest("no local checkout at the pinned upstream revision")
        package = self.copy_package()

        result = self.run_verifier(package, "--source", str(source))

        self.assertEqual(result.returncode, 0, self.output(result))
        self.assertIn("patch applies cleanly", result.stdout)

        # Git silently skips unrelated patch paths when run inside a subdirectory.
        nested = self.run_verifier(package, "--source", str(source / "skills/case-review/tests"))
        self.assertEqual(nested.returncode, 1, self.output(nested))
        self.assertIn("root", nested.stderr)

    @staticmethod
    def find_clean_upstream_checkout() -> Optional[Path]:
        candidates = []
        configured = os.environ.get("REVERSE_SKILL_UPSTREAM")
        if configured:
            return Path(configured).resolve()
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
