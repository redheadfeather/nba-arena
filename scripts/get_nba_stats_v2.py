"""
Scrape NBA player data from ESPN boxscore pages using Firefox.
"""
from playwright.sync_api import sync_playwright
import json

def get_game_boxscore(page, game_id):
    """Navigate to a specific game's boxscore and extract player stats."""
    url = f"https://www.espn.com/nba/boxscore/_/gameId/{game_id}"
    print(f"  Loading: {url}")

    try:
        page.goto(url, timeout=60000)
        page.wait_for_load_state('domcontentloaded', timeout=30000)
        page.wait_for_timeout(3000)

        # Get teams playing
        try:
            away_name = page.locator('.scoreboard .away .team-name a').text_content()
            home_name = page.locator('.scoreboard .home .team-name a').text_content()
            game_title = f"{away_name} @ {home_name}"
        except:
            away_name = "Away"
            home_name = "Home"
            game_title = f"Game {game_id}"

        print(f"  Game: {game_title}")

        players = []

        # Look for table with player stats
        # ESPN boxscore has tables with headers like MIN, PTS, REB, AST etc.
        stat_tables = page.locator('.boxscore-table').all()

        for table in stat_tables:
            try:
                rows = table.locator('tbody tr').all()
                for row in rows:
                    # Get player name from first column
                    try:
                        name_cell = row.locator('td').first
                        name = name_cell.text_content()

                        if name and len(name.strip()) > 0 and not name.strip().startswith('TEAM'):
                            # Get all stat cells
                            all_cells = row.locator('td').all_text_contents()
                            stats = [c.strip() for c in all_cells if c.strip()]

                            if len(stats) > 1:  # Has name + at least one stat
                                players.append({
                                    'name': name.strip(),
                                    'stats': stats[1:]  # Skip name cell, keep stats
                                })
                    except:
                        continue
            except:
                continue

        print(f"  Found {len(players)} players")

        return {
            'game_id': game_id,
            'game_title': game_title,
            'url': url,
            'players': players
        }

    except Exception as e:
        print(f"  Error: {e}")
        return {
            'game_id': game_id,
            'game_title': f"Game {game_id}",
            'url': url,
            'error': str(e),
            'players': []
        }

def main():
    date_str = "20260317"

    # Known game IDs from the scoreboard
    game_ids = [
        '401810846',  # Heat vs Hornets
        '401810847',  # Thunder vs Magic
        '401810848',  # Pistons vs Wizards
        '401810849',  # Celtics vs Knicks
        '401810850',  # Bulls vs Hawks
        '401810851',  # Nets vs Cavaliers
        '401810852',  # Grizzlies vs Mavericks
        '401810853',  # Rockets vs Spurs
    ]

    all_data = {
        'date': date_str,
        'games': []
    }

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()

        for game_id in game_ids:
            print(f"\nProcessing game {game_id}...")
            game_data = get_game_boxscore(page, game_id)
            all_data['games'].append(game_data)

            # Save progress
            with open(f'nba_stats_{date_str}.json', 'w', encoding='utf-8') as f:
                json.dump(all_data, f, ensure_ascii=False, indent=2)

        browser.close()

    # Print summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    for game in all_data['games']:
        print(f"\n{game['game_title']} ({game['game_id']})")
        if game.get('error'):
            print(f"  ERROR: {game['error']}")
        else:
            print(f"  {len(game['players'])} players")
            for p in game['players'][:5]:
                print(f"    - {p['name']}: {p['stats'][:5]}...")  # First 5 stats

    # Save final
    with open(f'nba_stats_{date_str}.json', 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    print(f"\nSaved to nba_stats_{date_str}.json")

if __name__ == "__main__":
    main()
