"""Capture DEV Lab -> 2. Guided Transforms (Filter/Derive, GroupBy, Pivot) screenshots into ss/."""

from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8501"
OUT = Path("ss")


def _open_transform(page, transform_param: str, filename: str) -> None:
    page.goto(f"{BASE}/?view=devlab&transform={transform_param}", wait_until="domcontentloaded")
    page.wait_for_selector("[data-testid='stAppViewContainer']", timeout=20000)
    page.wait_for_timeout(2500)
    page.locator("[role='tab']").nth(1).click(force=True)
    page.wait_for_timeout(3000)
    page.screenshot(path=str(OUT / filename), full_page=True)
    print(f"Saved {filename}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2).new_page()

        _open_transform(page, "filter", "7_4_transformed_price_categories.png")
        _open_transform(page, "aggregate", "7_4_groupby_aggregation.png")
        _open_transform(page, "pivot", "7_4_pivot_city_category.png")

        b.close()


if __name__ == "__main__":
    main()
