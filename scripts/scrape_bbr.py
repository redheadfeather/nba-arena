"""
Scrape complete NBA player data from Basketball Reference.
This site has full rosters including players who didn't play.
"""
from playwright.sync_api import sync_playwright
import json
import re

# Game date: March 17, 2026
DATE = "2026-03-17"

# Game URLs on Basketball Reference
GAME_URLS = [
    "https://www.basketball-reference.com/boxscores/202603170MIA.html",  # Heat vs Hornets
    "https://www.basketball-reference.com/boxscores/202603170OKC.html",  # Thunder vs Magic
    "https://www.basketball-reference.com/boxscores/202603170DET.html",  # Pistons vs Wizards
    "https://www.basketball-reference.com/boxscores/202603170IND.html",  # Pacers vs Knicks
    "https://www.basketball-reference.com/boxscores/202603170CLE.html",  # Cavaliers vs Bucks
    "https://www.basketball-reference.com/boxscores/202603170PHO.html",  # Suns vs Timberwolves
    "https://www.basketball-reference.com/boxscores/202603170PHI.html",  # 76ers vs Nuggets
    "https://www.basketball-reference.com/boxscores/202603170SAS.html",  # Spurs vs Kings
]

def scrape_game(page, url):
    """Scrape a single game for complete roster and stats."""
    print(f"Loading: {url}")
    page.goto(url, timeout=60000)
    page.wait_for_load_state('domcontentloaded')
    page.wait_for_timeout(3000)

    # Scroll to load all content
    for _ in range(3):
        page.evaluate("window.scrollBy(0, 800)")
        page.wait_for_timeout(500)

    # Get game title
    try:
        title = page.locator('h1').first.text_content()
    except:
        title = "NBA Game"

    print(f"  Title: {title}")

    # Find team names
    teams = page.locator('.teams h3').all_text_contents()
    print(f"  Teams: {teams}")

    # Find all player rows in the boxscore table
    # Basketball Reference has tables with player stats
    all_players = []

    # Look for the "Basic Boxscore" table which has all players
    tables = page.locator('.stats_table').all()
    print(f"  Found {len(tables)} stats tables")

    for table in tables:
        # Get team name from table header
        try:
            team_header = table.locator('thead th').first.text_content()
        except:
            team_header = "Unknown"

        # Get player rows
        rows = table.locator('tbody tr').all()

        for row in rows:
            # Skip header rows (class contains "over_header" or "under_header")
            row_class = row.get_attribute('class') or ""
            if 'header' in row_class:
                continue

            # Get player name
            try:
                name_cell = row.locator('th, td').first
                name_link = name_cell.locator('a')
                if name_link.count() > 0:
                    name = name_link.text_content()
                else:
                    name = name_cell.text_content()
            except:
                continue

            if not name or name.strip() == '':
                continue

            # Skip team totals row
            if 'team' in name.lower():
                continue

            # Get all stats from this row
            try:
                cells = row.locator('td').all_text_contents()
                stat_labels = ['MP', 'FG', 'FGA', 'FG%', '3P', '3PA', '3P%', 'FT', 'FTA', 'FT%', 'ORB', 'DRB', 'TRB', 'AST', 'STL', 'BLK', 'TOV', 'PF', 'PTS', '+/-']

                stats = {}
                for i, cell in enumerate(cells):
                    if i < len(stat_labels):
                        stats[stat_labels[i]] = cell.strip()

                # Check if player actually played (has minutes)
                if stats.get('MP', '0') == '0' or stats.get('MP') == '':
                    # Didn't play - still add to roster
                    all_players.append({
                        'team': team_header,
                        'name': name.strip(),
                        'played': False,
                        'stats': stats
                    })
                else:
                    # Played
                    all_players.append({
                        'team': team_header,
                        'name': name.strip(),
                        'played': True,
                        'stats': stats
                    })
            except Exception as e:
                continue

    return {
        'url': url,
        'title': title,
        'teams': teams,
        'players': all_players
    }

def main():
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()

        all_games = []

        for url in GAME_URLS:
            try:
                result = scrape_game(page, url)
                all_games.append(result)
                print(f"  Found {len(result['players'])} players")
            except Exception as e:
                print(f"  Error: {e}")
                all_games.append({'url': url, 'error': str(e)})

        browser.close()

    # Save raw data
    with open('nba_br_data.json', 'w', encoding='utf-8') as f:
        json.dump(all_games, f, ensure_ascii=False, indent=2)

    print(f"\nSaved {len(all_games)} games to nba_br_data.json")

    # Print sample
    if all_games:
        print("\nSample from first game:")
        g = all_games[0]
        print(f"Title: {g.get('title')}")
        print(f"Teams: {g.get('teams')}")
        print(f"Players: {len(g.get('players', []))}")
        for p in g.get('players', [])[:5]:
            print(f"  - {p['name']} ({p['team']}) - Played: {p['played']}")

if __name__ == "__main__":
    main()
