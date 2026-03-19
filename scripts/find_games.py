"""
Find correct game URLs from Basketball Reference scoreboard.
"""
from playwright.sync_api import sync_playwright
import json

DATE = "2026-03-17"

def main():
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()

        # Go to the daily scoreboard
        url = f"https://www.basketball-reference.com/boxscores/index.fcgi?date={DATE}"
        print(f"Loading scoreboard: {url}")

        try:
            page.goto(url, timeout=60000)
            page.wait_for_load_state('domcontentloaded')
            page.wait_for_timeout(3000)

            # Take screenshot
            page.screenshot(path='bbr_scoreboard.png', full_page=True)
            print("Screenshot saved: bbr_scoreboard.png")

            # Find all game links
            links = page.locator('a[href*="/boxscores/"]').all()
            print(f"Found {len(links)} boxscore links")

            game_urls = []
            for link in links[:20]:
                href = link.get_attribute('href')
                text = link.text_content()
                if href and '2026' in href:
                    game_urls.append(href)
                    print(f"  {href} - {text}")

            # Save URLs
            with open('game_urls.json', 'w') as f:
                json.dump(game_urls, f)

            print(f"\nFound {len(game_urls)} game URLs")

        except Exception as e:
            print(f"Error: {e}")

        browser.close()

if __name__ == "__main__":
    main()
