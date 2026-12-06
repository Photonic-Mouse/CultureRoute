"""Capture genuine screenshots of the running CultureRoute Streamlit app into ss/."""

from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = "http://localhost:8501"
OUT_DIR = Path(__file__).resolve().parent.parent / "ss"


def _wait_for_streamlit(page, wait_ms: int = 2500) -> None:
    page.wait_for_selector("[data-testid='stAppViewContainer']", timeout=20000)
    page.wait_for_timeout(wait_ms)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page = context.new_page()

        # 1. 8.1 Cultural Representation (Stacked Bar + Metrics + Table)
        page.goto(f"{BASE_URL}/?view=insights", wait_until="domcontentloaded")
        _wait_for_streamlit(page, 3000)
        page.screenshot(path=str(OUT_DIR / "8_1_cultural_shares_stacked.png"), full_page=True)
        print("Saved 8_1_cultural_shares_stacked.png")

        # 2. 8.1 Cultural Representation (Donut Charts)
        page.get_by_text("Three-Population Donut Charts & Category Pie Chart").click()
        page.wait_for_timeout(2000)
        page.screenshot(path=str(OUT_DIR / "8_1_cultural_shares_donuts.png"), full_page=True)
        print("Saved 8_1_cultural_shares_donuts.png")

        # 3. 8.3 Event Footfall Imputation (MLE Holdout)
        page.get_by_role("tab", name="3. Event Footfall Imputation (MLE Holdout)").click()
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT_DIR / "8_3_event_footfall_imputation.png"), full_page=True)
        print("Saved 8_3_event_footfall_imputation.png")

        # 4. 8.2 Opening-Hour Completeness / activities_poi profile in DEV Lab
        page.goto(f"{BASE_URL}/?view=devlab&table=activities_poi", wait_until="domcontentloaded")
        _wait_for_streamlit(page, 2500)
        page.screenshot(path=str(OUT_DIR / "8_2_activities_poi_profile.png"), full_page=True)
        print("Saved 8_2_activities_poi_profile.png")

        # 5. 7.3 Missing-value checks for events_festivals in DEV Lab
        page.goto(f"{BASE_URL}/?view=devlab&table=events_festivals", wait_until="domcontentloaded")
        _wait_for_streamlit(page, 2500)
        page.screenshot(path=str(OUT_DIR / "7_3_missing_values_events.png"), full_page=True)
        print("Saved 7_3_missing_values_events.png")

        # 6. 7.2 India filtering and POI interaction matching (DEV Lab Tab 2A)
        page.get_by_text("2. Guided Transforms").click()
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT_DIR / "7_2_india_filtering_telemetry.png"), full_page=True)
        print("Saved 7_2_india_filtering_telemetry.png")

        # 7. 7.4 Transformed price categories (DEV Lab Tab 2B)
        page.get_by_text("B. Filter & Derive Categories (Price Discretisation)").click()
        page.wait_for_timeout(2000)
        page.screenshot(path=str(OUT_DIR / "7_4_transformed_price_categories.png"), full_page=True)
        print("Saved 7_4_transformed_price_categories.png")

        # 8. 7.1 Datasets reconciliation (Datasets screen)
        page.goto(f"{BASE_URL}/?view=datasets", wait_until="domcontentloaded")
        _wait_for_streamlit(page, 3000)
        page.screenshot(path=str(OUT_DIR / "7_1_datasets_reconciliation.png"), full_page=True)
        print("Saved 7_1_datasets_reconciliation.png")

        browser.close()


if __name__ == "__main__":
    main()
