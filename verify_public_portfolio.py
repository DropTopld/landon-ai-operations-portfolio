# author: codex | 2026-08-05
"""Verify local portfolio pages, media, links, and responsive layout."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent
REPORT = ROOT / "portfolio_verification.json"
EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PAGES = [ROOT / "index.html", ROOT / "roboflow-demo.html"]
VIEWPORTS = {"desktop": {"width": 1440, "height": 1000}, "mobile": {"width": 390, "height": 844}}
FORBIDDEN = re.compile(
    "(?i)("
    + "|".join(
        [
            "only" + "fans",
            "h" + "iv",
            "viral" + " load",
            "api[_ -]?" + "key",
            "pass" + "word",
            "sec" + "ret",
            "landondavis287" + "@yahoo",
            "904[ -]?707[ -]?" + "4601",
        ]
    )
    + ")"
)


def main() -> int:
    checks: list[dict[str, object]] = []
    privacy_hits: list[str] = []
    for path in ROOT.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".html", ".css", ".md", ".py", ".json"}:
            text = path.read_text(encoding="utf-8", errors="ignore")
            if FORBIDDEN.search(text):
                privacy_hits.append(str(path.relative_to(ROOT)))

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=EDGE_PATH)
        for name, viewport in VIEWPORTS.items():
            page = browser.new_page(viewport=viewport)
            for path in PAGES:
                errors: list[str] = []
                page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
                page.goto(path.as_uri(), wait_until="load")
                page.wait_for_timeout(300)
                images = page.locator("img").evaluate_all(
                    "els => els.map(e => ({src: e.getAttribute('src'), loaded: e.complete && e.naturalWidth > 0}))"
                )
                local_links = page.locator('a[href]:not([href^="http"]):not([href^="#"]):not([href^="mailto:"])').evaluate_all(
                    "els => els.map(e => e.getAttribute('href'))"
                )
                missing_links = [
                    href
                    for href in local_links
                    if href and not (path.parent / href.split("#", 1)[0]).exists()
                ]
                overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
                screenshot = ROOT / f"verification_{path.stem}_{name}.png"
                page.screenshot(path=str(screenshot), full_page=True)
                checks.append(
                    {
                        "page": path.name,
                        "viewport": name,
                        "images": images,
                        "missing_local_links": missing_links,
                        "horizontal_overflow": overflow,
                        "console_errors": errors,
                        "screenshot": screenshot.name,
                    }
                )
            page.close()
        browser.close()

    passed = not privacy_hits and all(
        not check["missing_local_links"]
        and not check["horizontal_overflow"]
        and not check["console_errors"]
        and all(image["loaded"] for image in check["images"])
        for check in checks
    )
    report = {
        "_author": "codex",
        "_created": "2026-08-05",
        "checked_et": datetime.now().astimezone().isoformat(timespec="seconds"),
        "passed": passed,
        "privacy_hits": privacy_hits,
        "checks": checks,
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
