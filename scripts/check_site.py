# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-QC-FOUNDATION-TOOLS — Browser checks

"""Audit a local build using Playwright and a verified copy of axe-core 4.14.1."""

import hashlib
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1] / "site"
AXE_SHA256 = "29348999450cdf2849a8e70b7912fc2da85a849da39c0d0d5394f51d4a9ed95c"


def audit(engine: Path, browser: str | None = None) -> None:
    """Check navigation, responsive layout and accessibility without network access."""
    source = engine.read_bytes()
    if hashlib.sha256(source).hexdigest() != AXE_SHA256:
        raise ValueError("Unexpected axe-core digest")
    pages = sorted(SITE.glob("*.html"))
    if not pages or not (SITE / "index.html").is_file():
        raise ValueError("Build the site first")
    urls = {page.as_uri() for page in pages}
    with sync_playwright() as driver:
        chromium = driver.chromium.launch(executable_path=browser)
        page = chromium.new_page(offline=True)
        for path in pages:
            for width in (320, 1280):
                page.set_viewport_size({"width": width, "height": 800})
                page.goto(path.as_uri())
                links = page.locator("a").evaluate_all("items => items.map(a => a.href)")
                if set(links) != urls:
                    raise ValueError(f"Local link-check failed on {path.name}: {links}")
                if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
                    raise ValueError(f"Horizontal overflow on {path.name} at {width}")
                page.add_script_tag(content=source.decode())
                issues = page.evaluate("async () => (await axe.run()).violations")
                if issues:
                    raise ValueError((path.name, width, [item["id"] for item in issues]))
                print(path.name, width, "links and axe-core passed")
        chromium.close()


if __name__ == "__main__":
    audit(Path(sys.argv[1]), *sys.argv[2:])
