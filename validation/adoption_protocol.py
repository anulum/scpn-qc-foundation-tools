# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Stateful installation and generated receipt checks
"""Exercise installation, interrupted updates and recovery in disposable consumers."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import settings
from hypothesis.stateful import (
    RuleBasedStateMachine,
    invariant,
    precondition,
    rule,
    run_state_machine_as_test,
)
from hypothesis.strategies import booleans
from syrupy.assertion import SnapshotAssertion
from syrupy.extensions.json import JSONSnapshotExtension

from adopt import adopt, verify

PRIOR = "4ed736b23ae74d15dcb579e2a3b8c5a8e1753e76"
SOURCE = "e8bf98bdbbdbbdb2cc0c33c4fe1d8dc47eda4ac4"
RECEIPT = "tools/shared-tools.json"
ISSUED = "533c248e3d9f12653a9aed279df77bb92b30135f"
ISSUED_RECEIPT = "27b38351ecd72151520c1a8072b1fe1d86b18221ce10c806fec8c48659a255b1"
WRITES = (
    "tests/test_foundation_facts.py",
    "tools/bootstrap_native_tools.py",
    "tools/check_dependency_alignment.py",
    "tools/workflow_rules.py",
    RECEIPT,
)
OWNED = {
    "tools/foundation.toml": b'[repository]\nname = "INSTALLER-EXAMPLE"\n',
    "tools/preflight.py": b'"""Run the local checks."""\n',
    "README.md": b"Receiver instructions\n",
}
OLD_DIGEST = "0af31735b2827fc275a2fc9f393a8d9bc18f5dc58e3d41308845ef3bfaf76db3"
NEW_DIGEST = "aab971550e22284bf054cfdde0e4ff3fe3e70b4a57f550e9bea21a63c79e9a66"
Image = dict[str, tuple[bytes, int, int]]


def consumer(folder: Path) -> Path:
    """Create the consumer with its own facts and a local check."""
    root = folder / "receiver"
    (root / "tools").mkdir(parents=True)
    (root / "tests").mkdir()
    for name, data in OWNED.items():
        (root / name).write_bytes(data)
    return root


def image(root: Path) -> Image:
    """Include content, access modes and write times in the comparison."""
    return {
        p.relative_to(root).as_posix(): (
            p.read_bytes(),
            p.stat().st_mode,
            p.stat().st_mtime_ns,
        )
        for p in root.rglob("*")
        if p.is_file()
    }


def previous(root: Path) -> None:
    """Install the 0.3.0 draft with the pinned installer from the 0.3.1 template source."""
    git = shutil.which("git")
    if git is None:
        raise RuntimeError("Git is required to read the pinned source")
    source = Path(__file__).resolve().parents[1]
    data = subprocess.check_output(
        [git, "--no-replace-objects", "-C", str(source), "show", SOURCE + ":adopt.py"],
        timeout=60,
    )
    assert (
        hashlib.sha256(data).hexdigest()
        == "461e4a9876dc900e35745aaa6ec5ae23e859200a3bff89871062a7593cfc5bef"
    )
    with TemporaryDirectory() as place:
        executable = Path(place) / "adopt.py"
        executable.write_bytes(data)
        subprocess.run(
            [
                sys.executable,
                "-ISB",
                "-Werror",
                str(executable),
                str(root),
                "--source",
                str(source),
                "--release",
                "0.3.0",
                "--revision",
                PRIOR,
            ],
            check=True,
            timeout=60,
            capture_output=True,
        )
    assert hashlib.sha256((root / RECEIPT).read_bytes()).hexdigest() == OLD_DIGEST


def issued_receiver(folder: Path) -> Path:
    """Rebuild the issued 0.2.5 installation from its receipt and verified templates."""
    root = consumer(folder)
    fixtures = Path(__file__).parent / "fixtures" / "0.2.5"
    receipt = (fixtures / RECEIPT).read_bytes()
    assert hashlib.sha256(receipt).hexdigest() == ISSUED_RECEIPT
    files: dict[str, str] = json.loads(receipt)["files"]
    assert len(files) == 10 and set(WRITES[:-1]) <= files.keys()
    source = Path(__file__).resolve().parents[1]
    for key, digest in files.items():
        if key in WRITES:
            raw = (fixtures / (key + ".txt")).read_bytes()
        else:
            raw = subprocess.check_output(
                [
                    "git",
                    "--no-replace-objects",
                    "-C",
                    str(source),
                    "cat-file",
                    "blob",
                    f"{SOURCE}:{key}",
                ],
                timeout=60,
            )
        assert hashlib.sha256(raw).hexdigest() == digest, key
        (root / key).write_bytes(
            raw.replace(b"{REPOSITORY_NAME}", b"INSTALLER-EXAMPLE", 1)
        )
    (root / RECEIPT).write_bytes(receipt)
    # Give unrelated files a distinctive mode and a time well before the trial.
    for key in image(root):
        (root / key).chmod(0o640)
        os.utime(root / key, (1_000_000_000, 1_000_000_000))
    assert verify(root, "0.2.5", ISSUED) == 10
    return root


@pytest.fixture(scope="module")
def issued_transition(
    tmp_path_factory: pytest.TempPathFactory,
) -> tuple[Path, Image, Image]:
    """Keep the verified baseline intact and observe a successful update in a copy."""
    folder = tmp_path_factory.mktemp("issued")
    clean = issued_receiver(folder)
    before = image(clean)
    trial = shutil.copytree(clean, folder / "completed")
    assert image(trial) == before
    order = adopt(trial, "0.3.1", SOURCE)
    after = image(trial)
    assert len(order) == len(set(order)) == 11
    assert set(before) == set(after) == set(order) | set(OWNED)
    assert tuple(k for k in order if before[k][0] != after[k][0]) == WRITES
    assert verify(trial, "0.3.1", SOURCE) == 10
    assert hashlib.sha256(after[RECEIPT][0]).hexdigest() == NEW_DIGEST
    return clean, before, after


def test_issued_upgrade(issued_transition: tuple[Path, Image, Image]) -> None:
    """Keep nine unrelated files byte, mode and time identical on the first upgrade."""
    clean, before, after = issued_transition
    assert image(clean) == before
    assert len(before.keys() - set(WRITES)) == 9
    assert {k for k in before if before[k] != after[k]} == set(WRITES)
    for key in WRITES:
        assert before[key][1] == after[key][1]


def refuse_partial(root: Path, broken_receipt: bool) -> None:
    """Reject both verification requests and a retry without making any writes."""
    partial = image(root)
    error = json.JSONDecodeError if broken_receipt else ValueError
    why = (
        None
        if broken_receipt
        else r"^local changes in tests/test_foundation_facts\.py$"
    )
    for version, revision in (("0.2.5", ISSUED), ("0.3.1", SOURCE)):
        with pytest.raises(error, match=why):
            verify(root, version, revision)
        assert image(root) == partial
    with pytest.raises(error, match=why):
        adopt(root, "0.3.1", SOURCE)
    assert image(root) == partial


@pytest.mark.parametrize(
    ("stop", "truncate"),
    [(key, False) for key in WRITES[:-1]] + [(key, True) for key in WRITES],
)
def test_incomplete_issued_upgrade(
    tmp_path: Path,
    issued_transition: tuple[Path, Image, Image],
    stop: str,
    truncate: bool,
) -> None:
    """Exercise four complete prefixes and five partial writes, then restore and retry."""
    clean, before, after = issued_transition
    trial = shutil.copytree(clean, tmp_path / "trial")
    assert image(trial) == before
    for key in WRITES:
        data = after[key][0]
        if key == stop and truncate:
            data = data[: len(data) // 2]
        (trial / key).write_bytes(data)
        if key == stop:
            break
    assert (trial / RECEIPT).read_bytes() == (
        after[RECEIPT][0][: len(after[RECEIPT][0]) // 2]
        if stop == RECEIPT
        else before[RECEIPT][0]
    )
    refuse_partial(trial, stop == RECEIPT)
    shutil.rmtree(trial)
    shutil.copytree(clean, trial)
    assert image(trial) == before == image(clean)
    assert verify(trial, "0.2.5", ISSUED) == 10
    adopt(trial, "0.3.1", SOURCE)
    restored = image(trial)
    assert restored.keys() == after.keys()
    for key in restored:
        assert restored[key][:2] == after[key][:2]
        if key not in WRITES:
            assert restored[key] == before[key]
    assert verify(trial, "0.3.1", SOURCE) == 10
    adopt(trial, "0.3.1", SOURCE)
    assert image(trial) == restored


class AdoptionHistory(RuleBasedStateMachine):
    """Track a separate receiver and the last verified restore point."""

    def __init__(self) -> None:
        """Start from an unassigned consumer and keep unrelated files intact."""
        super().__init__()
        self.directory = TemporaryDirectory()
        self.root = consumer(Path(self.directory.name))
        self.backup = self.root.parent / "backup"
        self.version = ""
        self.edited = False
        self.expected = image(self.root)
        self.checkpoint()

    def checkpoint(self) -> None:
        """Retain the last clean consumer tree, including its file modes."""
        if self.backup.exists():
            shutil.rmtree(self.backup)
        shutil.copytree(self.root, self.backup)
        self.expected = image(self.root)
        assert image(self.backup) == self.expected

    @precondition(lambda self: not self.version)
    @rule()
    def receive_draft(self) -> None:
        """Model a consumer arriving with the superseded receipt."""
        previous(self.root)
        self.version = "0.3.0"
        self.checkpoint()

    @precondition(lambda self: not self.edited)
    @rule()
    def install(self) -> None:
        """Allow a first install or an upgrade and require byte-stable replays."""
        before = image(self.root)
        paths = adopt(self.root, "0.3.1", SOURCE)
        after = image(self.root)
        assert len(paths) == len(set(paths)) == 11
        assert set(after) == set(paths) | set(OWNED)
        assert hashlib.sha256(after[RECEIPT][0]).hexdigest() == NEW_DIGEST
        if self.version == "0.3.1":
            assert before == after
        elif self.version == "0.3.0":
            assert before.keys() == after.keys()
            assert {k for k in before if after[k] != before[k]} == {
                RECEIPT,
                "tools/workflow_rules.py",
                "tools/bootstrap_native_tools.py",
                "tools/check_dependency_alignment.py",
            }
        self.version = "0.3.1"
        self.checkpoint()

    @precondition(lambda self: bool(self.version) and not self.edited)
    @rule(receipt=booleans())
    def interrupt(self, receipt: bool) -> None:
        """Simulate a truncated managed file or an incomplete receipt."""
        name = RECEIPT if receipt else "tools/workflow_rules.py"
        (self.root / name).write_bytes(self.expected[name][0][:-8])
        self.edited = True
        self.expected[name] = image(self.root)[name]

    @precondition(lambda self: self.edited)
    @rule()
    def recover(self) -> None:
        """Restore the last verified copy before retrying an update."""
        shutil.rmtree(self.root)
        shutil.copytree(self.backup, self.root)
        self.expected = image(self.backup)
        self.edited = False

    @rule()
    def reject_superseded(self) -> None:
        """Refuse an obsolete installation request without changing the consumer."""
        with pytest.raises(ValueError, match="superseded template candidate"):
            adopt(self.root, "0.3.0", PRIOR)

    @invariant()
    def inspect(self) -> None:
        """Require exact files and a valid receipt or a refusal without writes."""
        assert image(self.root) == self.expected
        for name, content in OWNED.items():
            assert self.expected[name][0] == content
        if not self.version:
            assert set(self.expected) == set(OWNED)
            return
        revision = PRIOR if self.version == "0.3.0" else SOURCE
        if self.edited:
            with pytest.raises(ValueError):
                verify(self.root, self.version, revision)
            with pytest.raises(ValueError):
                adopt(self.root, "0.3.1", SOURCE)
        else:
            assert verify(self.root, self.version, revision) == 10
        assert image(self.root) == self.expected

    def teardown(self) -> None:
        """Release only this machine's temporary directory."""
        self.directory.cleanup()


def test_histories() -> None:
    """Generate reproducible interleavings, including rejection and recovery."""
    run_state_machine_as_test(
        AdoptionHistory,
        settings=settings(
            max_examples=20, stateful_step_count=12, derandomize=True, deadline=None
        ),
    )


def test_restore_and_retry() -> None:
    """Cover both interruption points deterministically on a real upgrade path."""
    state = AdoptionHistory()
    try:
        state.receive_draft()
        for receipt in (False, True):
            state.inspect()
            state.interrupt(receipt=receipt)
            state.inspect()
            state.reject_superseded()
            state.inspect()
            state.recover()
            state.inspect()
            state.install()
            state.inspect()
        state.install()
        state.inspect()
    finally:
        state.teardown()


def test_rendered_receipt(tmp_path: Path, snapshot: SnapshotAssertion) -> None:
    """Compare a fresh installation's report and every rendered file with the reference."""
    root = consumer(tmp_path)
    written = adopt(root, "0.3.1", SOURCE)
    data = (root / RECEIPT).read_bytes()
    observed = {
        k: hashlib.sha256(v[0]).hexdigest()
        for k, v in image(root).items()
        if k not in OWNED
    }
    snapshot.with_defaults(extension_class=JSONSnapshotExtension).assert_match(
        {
            "paths": written,
            "receipt": json.loads(data),
            "rendered": observed,
            "verified": verify(root, "0.3.1", SOURCE),
        }
    )
