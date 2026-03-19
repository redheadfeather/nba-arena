"""Extract NBA player stats from boxscore page."""
from playwright.sync_api import sync_playwright
import json

def extract_boxscore_data(page, game_id):
    url = f"https://www.espn.com/nba/boxscore/_/gameId/{game_id}"
    print(f"\nLoading: {url}")

    page.goto(url, timeout=60000)
    page.wait_for_load_state('domcontentloaded', timeout=30000)

    # Wait for JavaScript to render content
    page.wait_for_timeout(5000)

    # Get game title - look for the section header with team names
    try:
        # The game title appears in the boxscore header
        title_elem = page.locator('.boxscore-header .team-name')
        if title_elem.count() >= 2:
            away = title_elem.first.text_content()
            home = title_elem.nth(1).text_content()
            game_title = f"{away} @ {home}"
        else:
            game_title = f"Game {game_id}"
    except:
        game_title = f"Game {game_id}"

    print(f"Game: {game_title}")

    # Find all player stat tables - look for tables with player data
    # ESPN uses figure elements with data
    players = []

    # Method 1: Look for the main boxscore table which contains player stats
    # The stats are in a table structure
    stat_rows = page.locator('table tbody tr').all()

    print(f"Found {len(stat_rows)} table rows")

    for row in stat_rows:
        try:
            cells = row.locator('td').all_text_contents()
            if cells and len(cells) > 0:
                # First cell is usually the player name
                first_cell = cells[0].strip()
                # Skip empty rows and headers
                if first_cell and first_cell != '' and not first_cell.isupper():
                    players.append(cells)
        except:
            continue

    print(f"Extracted {len(players)} player rows")

    # Try to get more details by looking at specific data
    # Check if there's a section with team names and scores
    try:
        team_info = page.locator('.scoreboard .team').all()
        if team_info:
            print(f"Found {len(team_info)} team entries")
    except:
        pass

    return {
        'game_id': game_id,
        'game_title': game_title,
        'url': url,
        'player_rows': players[:30]  # Limit to 30 players
    }

def main():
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

    all_data = {'games': []}

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()

        for game_id in game_ids:
            result = extract_boxscore_data(page, game_id)
            all_data['games'].append(result)

            # Print sample of first game
            if game_id == '401810846':
                print("\n--- Sample data from first game ---")
                for row in result['player_rows'][:10]:
                    print(row[:8])  # First 8 columns

        browser.close()

    # Save
    with open('nba_boxscore_data.json', 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    print(f"\nSaved {len(all_data['games'])} games to nba_boxscore_data.json")

if __name__ == "__main__":
    main()
