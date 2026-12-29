# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Pinned adoption regression tests
"""Exercise adoption with real pinned Git snapshots and temporary receivers."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from adopt import FACTS, MANIFEST, PINS, adopt, verify
from validation import RELEASES
from validation.consumer import check_installation, check_refusal, prepare


class Adoption(unittest.TestCase):
    """A refusal must leave the receiver unchanged."""

    def setUp(self) -> None:
        """Prepare a disposable checkout with consumer-owned facts."""
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tools").mkdir()
        (self.root / "tests").mkdir()
        (self.root / FACTS).write_text('[repository]\nname = "EXAMPLE"\n')
        self.manifest = self.root / MANIFEST
        self.tool = self.root / "tools/workflow_rules.py"

    def snapshot(self) -> dict[Path, bytes]:
        """Compare all bytes, including consumer-owned paths."""
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def install(self, release: str = "0.3.1") -> None:
        """Install the requested snapshot from the producer history."""
        adopt(self.root, release, PINS[release][0])

    @staticmethod
    def run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
        """Capture a bounded tool invocation for the caller's status checks.

        Parameters
        ----------
        command : list[str]
            Resolved executable and its arguments.

        Returns
        -------
        subprocess.CompletedProcess[str]
            Status and both output streams.
        """
        return subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=60
        )

    def refuse(self, reason: str) -> None:
        """Check both the failure and absence of writes."""
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, reason):
            self.install()
        self.assertEqual(self.snapshot(), before)

    def test_earlier_releases(self) -> None:
        """Keep the verified 0.3.1 receipt for every earlier issued pin."""
        self.install()
        before = self.snapshot()
        for release, _ in RELEASES:
            with self.subTest(release=release):
                with self.assertRaisesRegex(ValueError, "^refusing a downgrade$"):
                    self.install(release)
                self.assertEqual(self.snapshot(), before)
        self.assertEqual(verify(self.root, "0.3.1", PINS["0.3.1"][0]), 10)

    def test_missing_install_source(self) -> None:
        """Require a real source when a fresh installation is permitted."""
        command = [
            sys.executable,
            "-IB",
            "adopt.py",
            str(self.root),
            "--source",
            str(self.root / "missing"),
            "--release",
            "0.2.5",
            "--revision",
            PINS["0.2.5"][0],
        ]
        before = self.snapshot()
        result = self.run_command(command)
        self.assertEqual(result.returncode, 2)
        self.assertIn("archive", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.snapshot(), before)

    def test_superseded_candidate(self) -> None:
        """Reject the withdrawn draft even with its original matching revision."""
        self.install()
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "superseded template candidate"):
            adopt(self.root, "0.3.0", "4ed736b23ae74d15dcb579e2a3b8c5a8e1753e76")
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(verify(self.root, "0.3.1", PINS["0.3.1"][0]), 10)

    def test_draft_from_the_previous_installer(self) -> None:
        """Verify an actual 0.3.0 receipt without writes and upgrade its files."""
        source = Path(__file__).resolve().parents[1]
        git = shutil.which("git")
        if git is None:
            self.fail("Git is required for the previous installer")
        installer = "e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4:adopt.py"
        previous = self.run_command(
            [git, "--no-replace-objects", "-C", str(source), "show", installer]
        )
        previous.check_returncode()
        data = previous.stdout.encode("utf-8")
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "461e4a9876dc900e35745aaa6ec5ae23e859200a3bff89871062a7593cfc5bef",
        )
        revision = "4ed736b23ae74d15dcb579e2a3b8c5a8e1753e76"
        with TemporaryDirectory() as tmp:
            script = Path(tmp) / "adopt.py"
            script.write_bytes(data)
            command = [sys.executable, "-ISB", str(script), str(self.root)]
            command += [
                "--source",
                str(source),
                "--release",
                "0.3.0",
                "--revision",
                revision,
            ]
            self.run_command(command).check_returncode()
        self.assertEqual(
            hashlib.sha256(self.manifest.read_bytes()).hexdigest(),
            "0af31735b2827fc275a2fc9f393a8d9bc18f5dc58e3d41308845ef3bfaf76db3",
        )
        before = self.snapshot()
        written = {path: path.stat().st_mtime_ns for path in before}
        self.assertEqual(verify(self.root, "0.3.0", revision), 10)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual({path: path.stat().st_mtime_ns for path in before}, written)
        self.install("0.3.1")
        self.assertEqual(verify(self.root, "0.3.1", PINS["0.3.1"][0]), 10)
        after = self.snapshot()
        self.assertEqual(before.keys(), after.keys())
        self.assertEqual(
            {path for path in before if before[path] != after[path]},
            {
                self.manifest,
                self.root / "tools/bootstrap_native_tools.py",
                self.root / "tools/check_dependency_alignment.py",
                self.tool,
            },
        )

    def test_unshared_destination(self) -> None:
        """Refuse a managed file with another hard link before changing any bytes."""
        self.install()
        alias = self.root / "original-rule.py"
        alias.hardlink_to(self.tool)
        before = self.snapshot()
        with self.assertRaisesRegex(
            ValueError, "unsafe target tools/workflow_rules.py"
        ):
            self.install("0.3.1")
        self.assertTrue(alias.samefile(self.tool))
        self.assertEqual(self.snapshot(), before)

    def test_consumer_owned_files(self) -> None:
        """Keep local facts and preflight outside the ten-template receipt."""
        revision = "e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4"
        preflight = Path("tools/preflight.py")
        (self.root / preflight).write_bytes(
            (Path(__file__).resolve().parents[1] / preflight)
            .read_bytes()
            .replace(b"SCPN-QC-FOUNDATION-TOOLS", b"EXAMPLE", 1)
        )
        local = self.snapshot()
        planned = adopt(self.root, "0.3.1", revision)
        receipt = json.loads(self.manifest.read_bytes())
        self.assertEqual(receipt["release"], "0.3.1")
        files = receipt["files"]
        self.assertEqual(len(files), 10)
        self.assertNotIn(str(preflight), files)
        self.assertNotIn(FACTS, files)
        self.assertCountEqual(planned, [*files, MANIFEST])
        inventory = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(
            hashlib.sha256(inventory).hexdigest(),
            "c799450c1bc2a67adaad0915349d646e719ccbd74d2f6b3cd84bbdc33de5de06",
        )
        self.assertEqual(verify(self.root, "0.3.1", revision), 10)
        for path, original in local.items():
            self.assertEqual(path.read_bytes(), original)
        before = self.snapshot()
        self.assertEqual(
            set(before), set(local) | {self.root / path for path in planned}
        )
        for path in before:
            os.utime(path, (1, 1))
        self.install("0.3.1")
        self.assertEqual(self.snapshot(), before)
        for path in before:
            self.assertEqual(path.stat().st_mtime, 1, path)
        with self.assertRaisesRegex(ValueError, "downgrade"):
            self.install("0.2.5")
        self.assertEqual(self.snapshot(), before)

    def test_verify_exact_release(self) -> None:
        """Reject both a different receipt and a mismatched source revision."""
        self.install()
        before = self.snapshot()
        for other in ("0.2.3", "0.2.4", "0.2.5", "0.3.0"):
            with self.subTest(release=other):
                with self.assertRaisesRegex(ValueError, "installed release"):
                    verify(self.root, other, PINS[other][0])
                with self.assertRaisesRegex(ValueError, "source revision"):
                    verify(self.root, "0.3.1", PINS[other][0])
        self.assertEqual(self.snapshot(), before)

    def test_offline_command(self) -> None:
        """Check an existing release even when Git is unavailable."""
        self.install()
        command = [
            sys.executable,
            "-IB",
            "adopt.py",
            str(self.root),
            "--verify-only",
            "--release",
            "0.3.1",
            "--revision",
            PINS["0.3.1"][0],
        ]
        before = self.snapshot()
        result = subprocess.run(
            command,
            env={**os.environ, "PATH": ""},
            text=True,
            capture_output=True,
            timeout=60,
            check=True,
        )
        self.assertEqual(json.loads(result.stdout), {"verified": 10})
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.snapshot(), before)
        result = subprocess.run(
            [*command, "--source", "."],
            check=False,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--source", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.snapshot(), before)

    def test_verify_damage(self) -> None:
        """A check must report a missing or changed file without repairing it."""
        release = "0.3.1"
        revision = PINS[release][0]
        with self.assertRaises(FileNotFoundError):
            verify(self.root, release, revision)
        self.install(release)
        original = self.tool.read_bytes()
        for data, reason in (
            (b"short", "header"),
            (original + b"# edit", "local changes"),
        ):
            self.tool.write_bytes(data)
            before = self.snapshot()
            with self.assertRaisesRegex(ValueError, reason):
                verify(self.root, release, revision)
            self.assertEqual(self.snapshot(), before)
        self.tool.unlink()
        with self.assertRaises(FileNotFoundError):
            verify(self.root, release, revision)
        self.assertFalse(self.tool.exists())
        self.tool.symlink_to(self.manifest)
        with self.assertRaisesRegex(ValueError, "unsafe target"):
            verify(self.root, release, revision)
        self.assertTrue(self.tool.is_symlink())

    def test_downgrade_before_source(self) -> None:
        """Check the installed receipt even when the requested source is absent."""
        self.install("0.3.1")
        missing = self.root / "absent-source"
        original = self.manifest.read_bytes()
        unknown = json.loads(original)
        unknown["release"] = "other"
        for receipt, reason in (
            (original, "^refusing a downgrade$"),
            (json.dumps(unknown).encode(), "^unknown installed source or version$"),
            (b"{}", "^invalid release manifest$"),
        ):
            with self.subTest(reason=reason):
                self.manifest.write_bytes(receipt)
                before = self.snapshot()
                times = {path: path.stat().st_mtime_ns for path in before}
                with self.assertRaisesRegex(ValueError, reason):
                    adopt(self.root, "0.2.5", PINS["0.2.5"][0], missing)
                self.assertEqual(self.snapshot(), before)
                self.assertFalse(missing.exists())
                self.assertEqual(
                    {path: path.stat().st_mtime_ns for path in before}, times
                )

    def test_archive_omission(self) -> None:
        """Reject an incomplete archive even when Git resolves the pinned commit."""
        with TemporaryDirectory() as tmp:
            source = Path(tmp)
            revision = PINS["0.3.1"][0]
            git = shutil.which("git")
            if git is None:
                self.fail("Git is required for the source archive")
            subprocess.run([git, "init", "-q", "--bare", tmp], check=True, timeout=60)
            subprocess.run(
                [git, "fetch", "-q", "--no-tags", str(Path.cwd()), revision],
                cwd=source,
                timeout=60,
                check=True,
            )
            (source / "info").mkdir(exist_ok=True)
            (source / "info/attributes").write_text(
                "tools/workflow_rules.py export-ignore\n"
            )
            before = self.snapshot()
            times = {path: path.stat().st_mtime_ns for path in before}
            with self.assertRaisesRegex(
                ValueError, "^source inventory differs from pin$"
            ):
                adopt(self.root, "0.3.1", revision, source)
            self.assertEqual(self.snapshot(), before)
            self.assertEqual({path: path.stat().st_mtime_ns for path in before}, times)

    def test_cli_written_paths(self) -> None:
        """The command reports exactly the pinned members and their receipt."""
        result = subprocess.run(
            [
                sys.executable,
                "-IB",
                "adopt.py",
                str(self.root),
                "--release",
                "0.3.1",
                "--revision",
                PINS["0.3.1"][0],
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
        files = json.loads(self.manifest.read_bytes())["files"]
        self.assertEqual(len(files), 10)
        self.assertCountEqual(result.stdout.splitlines(), [*files, MANIFEST])
        self.assertTrue(all((self.root / key).is_file() for key in files))

    def test_linked_root(self) -> None:
        """Refuse a linked checkout before the first write, via both public entry points."""
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        before = self.snapshot()
        revision = PINS["0.2.0"][0]
        with self.subTest(entry="api"), self.assertRaisesRegex(ValueError, "root link"):
            adopt(alias, "0.2.0", revision)
        command = [
            sys.executable,
            "-IB",
            "adopt.py",
            str(alias),
            "--release",
            "0.2.0",
            "--revision",
            revision,
        ]
        result = self.run_command(command)
        self.assertEqual(result.returncode, 2)
        self.assertIn("root link", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_wrong_revision(self) -> None:
        """A different commit cannot stand in for the selected version."""
        before = self.snapshot()
        for version, other in (
            ("0.2.0", "0.2.1"),
            ("unknown", "0.2.1"),
            ("0.2.5", "0.3.0"),
            ("0.3.0", "0.2.5"),
            ("0.3.0", "0.3.1"),
            ("0.3.1", "0.3.0"),
            ("0.2.5", "0.3.1"),
            ("0.3.1", "0.2.5"),
        ):
            with (
                self.subTest(release=version),
                self.assertRaisesRegex(ValueError, "source revision"),
            ):
                adopt(self.root, version, PINS[other][0])
        self.assertEqual(self.snapshot(), before)

    def test_provenance(self) -> None:
        """Reject self-consistent local edits as well as incomplete inventories."""
        self.install()
        original = self.manifest.read_bytes()
        for field, value, reason in (
            ("source", "other", "unknown installed source"),
            ("release", "0.2.1", "unrecognised installed inventory"),
            ("release", "unknown", "unknown installed source"),
        ):
            doc = json.loads(original)
            doc[field] = value
            self.manifest.write_text(json.dumps(doc))
            self.refuse(reason)
        doc = json.loads(original)
        del doc["files"]["tools/workflow_rules.py"]
        self.manifest.write_text(json.dumps(doc))
        self.refuse("inventory")
        self.manifest.write_bytes(original)
        with self.tool.open("ab") as file:
            file.write(b"# local change\n")
        self.refuse("local changes")
        doc = json.loads(original)
        doc["files"]["tools/workflow_rules.py"] = hashlib.sha256(
            self.tool.read_bytes().replace(b"EXAMPLE", b"{REPOSITORY_NAME}", 1)
        ).hexdigest()
        self.manifest.write_text(json.dumps(doc))
        self.refuse("inventory")

    def test_ownership(self) -> None:
        """Refuse unknown files and links without removing them."""
        self.tool.write_bytes(b"local")
        self.refuse("unmanaged")
        self.tool.unlink()
        self.tool.symlink_to(self.root / FACTS)
        self.refuse("unsafe target")
        self.assertTrue(self.tool.is_symlink())
        self.tool.unlink()
        (self.root / "tests/test_release_rules.py").write_bytes(b"local")
        self.refuse("unmanaged")

    def test_malformed_inputs(self) -> None:
        """Reject duplicate fields, bad headers and ambiguous repository names."""
        facts = self.root / FACTS
        original = facts.read_bytes()
        facts.write_text('[repository]\nname = "../other"\n')
        self.refuse("invalid repository")
        facts.write_bytes(original)
        self.install()
        self.tool.write_bytes(b"short")
        self.refuse("unexpected header")
        self.manifest.write_text("{}")
        self.refuse("invalid release manifest")
        self.manifest.write_text('{"release":1,"release":2}')
        self.refuse("duplicate manifest")
        self.manifest.unlink()
        self.tool.unlink()
        (self.root / "tools").rename(self.root / "other")
        (self.root / "tools").symlink_to(self.root / "other")
        self.refuse("unsafe target directory")

    def test_receiving_project_contract(self) -> None:
        """Refuse a wrong receipt or a change to either consumer-owned file."""
        local = self.root / "tools/preflight.py"
        preflight = Path(__file__).resolve().parents[1] / "tools/preflight.py"
        local.write_bytes(
            preflight.read_bytes().replace(b"SCPN-QC-FOUNDATION-TOOLS", b"EXAMPLE", 1)
        )
        facts = (self.root / FACTS).read_bytes()
        original = local.read_bytes()
        self.install()
        check_installation(self.root, facts, original)
        receipt = json.loads(self.manifest.read_bytes())
        for path, data, reason in (
            (
                self.manifest,
                json.dumps(receipt | {"release": "0.2.5"}).encode(),
                "receipt",
            ),
            (self.manifest, json.dumps(receipt | {"files": {}}).encode(), "receipt"),
            (self.root / FACTS, facts + b"# edit\n", "consumer facts"),
            (local, original + b"# edit\n", "consumer preflight"),
        ):
            with self.subTest(file=path.name, reason=reason):
                clean = path.read_bytes()
                path.write_bytes(data)
                before = self.snapshot()
                with self.assertRaisesRegex(RuntimeError, reason):
                    check_installation(self.root, facts, original)
                self.assertEqual(self.snapshot(), before)
                path.write_bytes(clean)
        check_installation(self.root, facts, original)
        self.assertEqual(verify(self.root, "0.3.1", PINS["0.3.1"][0]), 10)

    def test_refusal_requires_the_edited_file(self) -> None:
        """Distinguish a clean tree and an unrelated edit from the expected refusal."""
        with TemporaryDirectory() as folder:
            root = Path(folder)
            prepare(root)
            adopt(root, "0.3.1", PINS["0.3.1"][0])
            command = [
                sys.executable,
                "-B",
                "-W",
                "error",
                str(root / "tools/check_shared_tools.py"),
                "--root",
                folder,
                "--json",
            ]
            clean = self.run_command(command)
            self.assertEqual(clean.returncode, 0, clean.stderr)
            with self.assertRaisesRegex(RuntimeError, "not rejected as expected"):
                check_refusal(clean)
            other = root / "tools/workflow_rules.py"
            data = other.read_bytes()
            other.write_bytes(data + b"# changed\n")
            unrelated = self.run_command(command)
            self.assertEqual(unrelated.returncode, 2, unrelated.stderr)
            self.assertIn(
                {
                    "code": "shared_file_differs_from_release",
                    "path": "tools/workflow_rules.py",
                },
                json.loads(unrelated.stdout)["reasons"],
            )
            with self.assertRaisesRegex(RuntimeError, "not rejected as expected"):
                check_refusal(unrelated)
            other.write_bytes(data)
            edited = root / "tools/foundation_facts.py"
            edited.write_bytes(edited.read_bytes() + b"# changed\n")
            check_refusal(self.run_command(command))
