# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Report dependency timings

"""Report dependency timings for the committed inventory."""

import json

from benchmarks import report

if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, allow_nan=False))
