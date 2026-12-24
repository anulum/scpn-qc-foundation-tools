# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Consumer process interface

"""Process interface provided by the receiving checkout."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import BinaryIO

class ChildUnavailableError(Exception): ...

def run_child(
    command: Sequence[str],
    *,
    cwd: Path,
    timeout: float,
    environment: Mapping[str, str] | None = ...,
    input_bytes: bytes | None = ...,
    stdout: BinaryIO | None = ...,
    stderr: BinaryIO | None = ...,
) -> tuple[int, bytes]: ...
