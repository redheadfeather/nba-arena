"""Test scraping a single game from Basketball Reference."""
from playwright.sync_api import sync_playwright
import json

def main():
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()

        url = "https://www.basketball-reference.com/boxscores/202603170CHO.html"
        print(f"Loading: {url}")

        page.goto(url, timeout=60000)
        page.wait_for_load_state('domcontentloaded', timeout=30000)
        page.wait_for_timeout(5000)

        # Take screenshot
        page.screenshot(path='test_bbr.png', full_page=True)
        print("Screenshot saved: test_bbr.png")

        # Get title
        title = page.locator('h1').first.text_content()
        print(f"Title: {title}")

        # Count tables
        tables = page.locator('table').count()
        print(f"Tables found: {tables}")

        # Find player rows
        player_rows = page.locator('tbody tr').all()
        print(f"Table rows: {len(player_rows)}")

        # Find tables with stats
        stat_tables = page.locator('table[id^="box-"]').all()
        print(f"Boxscore tables: {len(stat_tables)}")

        for i, t in enumerate(stat_tables[:2]):
            print(f"\nTable {i}: {t.get_attribute('id')}")
            rows = t.locator('tbody tr').all()
            print(f"  Rows: {len(rows)}")

            for row in rows[:5]:
                cells = row.locator('th, td').all_text_contents()
                if cells:
                    print(f"    {cells[:5]}")

        browser.close()
        print("\nDone!")

if __name__ == "__main__":
    main()
