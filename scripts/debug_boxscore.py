"""Debug: take screenshot of boxscore page to inspect structure."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.firefox.launch(headless=True)
    page = browser.new_page()

    url = "https://www.espn.com/nba/boxscore/_/gameId/401810846"
    print(f"Loading: {url}")

    page.goto(url, timeout=60000)
    page.wait_for_load_state('domcontentloaded', timeout=30000)
    page.wait_for_timeout(5000)

    # Save screenshot
    page.screenshot(path='debug_boxscore.png', full_page=True)
    print("Screenshot saved: debug_boxscore.png")

    # Get HTML structure hints
    content = page.content()
    print(f"HTML length: {len(content)}")

    # Find all tables
    tables = page.locator('table').count()
    print(f"Number of tables: {tables}")

    # Try different selectors
    print("\nTrying selectors:")
    selectors = [
        '.boxscore-table',
        '.player-stats',
        'table.stats-table',
        '.mod-player',
        'tr.player-row',
        'td.player-name',
    ]

    for sel in selectors:
        count = page.locator(sel).count()
        if count > 0:
            print(f"  {sel}: {count} elements")

    # Print first few table headers
    all_tables = page.locator('table').all()
    for i, table in enumerate(all_tables[:3]):
        print(f"\nTable {i}:")
        try:
            headers = table.locator('th').all_text_contents()
            print(f"  Headers: {headers[:10]}")
        except:
            pass

    browser.close()
