from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8501"
OUT = Path("ss")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2).new_page()

        # 7.1 Datasets reconciliation
        page.goto(f"{BASE}/?view=datasets", wait_until="domcontentloaded")
        page.wait_for_selector("[data-testid='stAppViewContainer']", timeout=20000)
        page.wait_for_timeout(3000)
        page.screenshot(path=str(OUT / "7_1_datasets_reconciliation.png"), full_page=True)
        print("Saved 7_1_datasets_reconciliation.png")

        # 7.2 India filtering & POI interaction matching (DEV Lab Tab 2A)
        page.goto(f"{BASE}/?view=devlab", wait_until="domcontentloaded")
        page.wait_for_selector("[data-testid='stAppViewContainer']", timeout=20000)
        page.wait_for_timeout(3000)
        page.get_by_text("Guided Transforms", exact=False).first.click(force=True)
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT / "7_2_india_filtering_telemetry.png"), full_page=True)
        print("Saved 7_2_india_filtering_telemetry.png")

        # 7.4 Transformed price categories (DEV Lab Tab 2B)
        page.get_by_text("Filter & Derive Categories", exact=False).first.click(force=True)
        page.wait_for_timeout(2000)
        page.screenshot(path=str(OUT / "7_4_transformed_price_categories.png"), full_page=True)
        print("Saved 7_4_transformed_price_categories.png")

        b.close()


if __name__ == "__main__":
    main()
