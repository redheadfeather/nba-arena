"""
Scrape complete NBA player data from Basketball Reference.
"""
from playwright.sync_api import sync_playwright
import json

# Correct game URLs from Basketball Reference
GAME_URLS = [
    "https://www.basketball-reference.com/boxscores/202603170CHO.html",
    "https://www.basketball-reference.com/boxscores/202603170DEN.html",
    "https://www.basketball-reference.com/boxscores/202603170MIL.html",
    "https://www.basketball-reference.com/boxscores/202603170MIN.html",
    "https://www.basketball-reference.com/boxscores/202603170NYK.html",
    "https://www.basketball-reference.com/boxscores/202603170ORL.html",
    "https://www.basketball-reference.com/boxscores/202603170SAC.html",
    "https://www.basketball-reference.com/boxscores/202603170WAS.html",
]

def scrape_game(page, url):
    """Scrape a single game for complete roster and stats."""
    print(f"\nLoading: {url}")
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

    # Find team names from the boxscore
    team_names = []
    try:
        # Look for team abbreviations in the score section
        team_scores = page.locator('.scorebox .teams a[href*="/teams/"]').all()
        for t in team_scores[:2]:
            team_names.append(t.text_content())
    except:
        pass

    print(f"  Teams: {team_names}")

    # Find all player rows in the boxscore table
    all_players = []

    # Basketball Reference uses tables with id like "box-[team]-game-basic"
    tables = page.locator('table[id^="box-"]').all()
    print(f"  Found {len(tables)} boxscore tables")

    for table in tables:
        # Get team abbreviation from table id
        table_id = table.get_attribute('id') or ""
        # e.g., "box-MIA-game-basic" -> "MIA"
        team_abbr = table_id.replace('box-', '').replace('-game-basic', '').replace('-game-advanced', '')

        if not team_abbr:
            team_abbr = "Unknown"

        # Get the team display name
        try:
            team_header = page.locator(f'a[href*="/{team_abbr}."]').first.text_content()
        except:
            team_header = team_abbr

        # Get player rows (skip header rows)
        rows = table.locator('tbody tr').all()

        for row in rows:
            # Skip header rows
            row_class = row.get_attribute('class') or ""
            if 'over_header' in row_class or 'under_header' in row_class or 'thead' in row_class:
                continue

            # Get player name from <th> cell
            try:
                name_cell = row.locator('th').first
                name_link = name_cell.locator('a')
                if name_link.count() > 0:
                    name = name_link.text_content()
                else:
                    name = name_cell.text_content()
            except:
                continue

            if not name or name.strip() == '' or 'Player' in name:
                continue

            # Skip team totals
            if 'team' in name.lower():
                continue

            # Get stats from <td> cells
            try:
                cells = row.locator('td')
                cell_count = cells.count()

                # Stat columns: MP, FG, FGA, FG%, 3P, 3PA, 3P%, FT, FTA, FT%, ORB, DRB, TRB, AST, STL, BLK, TOV, PF, PTS, +/-
                # But we only need key stats

                mp = ""
                pts = ""
                reb = ""
                ast = ""
                fg = ""
                three_pt = ""
                ft = ""

                if cell_count >= 19:
                    mp = cells.nth(0).text_content()
                    fg = cells.nth(1).text_content()
                    three_pt = cells.nth(3).text_content()
                    ft = cells.nth(5).text_content()
                    orb = cells.nth(7).text_content()
                    drb = cells.nth(8).text_content()
                    reb = cells.nth(9).text_content()
                    ast = cells.nth(10).text_content()
                    stl = cells.nth(11).text_content()
                    blk = cells.nth(12).text_content()
                    tov = cells.nth(13).text_content()
                    pf = cells.nth(14).text_content()
                    pts = cells.nth(18).text_content()

                # Check if played (MP > 0)
                played = mp not in ['', '0', 'DNP', '0:00']

                all_players.append({
                    'team_abbr': team_abbr,
                    'team': team_header if team_header else team_abbr,
                    'name': name.strip(),
                    'played': played,
                    'mp': mp,
                    'pts': pts,
                    'reb': reb,
                    'ast': ast,
                    'fg': fg,
                    '3pt': three_pt,
                    'ft': ft
                })
            except Exception as e:
                continue

    print(f"  Found {len(all_players)} player entries")

    return {
        'url': url,
        'title': title,
        'teams': team_names,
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
            except Exception as e:
                print(f"  Error: {e}")
                all_games.append({'url': url, 'error': str(e)})

        browser.close()

    # Save raw data
    with open('nba_br_full.json', 'w', encoding='utf-8') as f:
        json.dump(all_games, f, ensure_ascii=False, indent=2)

    print(f"\nSaved {len(all_games)} games to nba_br_full.json")

    # Print sample
    print("\n" + "="*60)
    for g in all_games:
        print(f"\nGame: {g.get('title', 'Unknown')}")
        teams = g.get('teams', [])
        if teams:
            print(f"Teams: {teams[0]} vs {teams[1]}")
        print(f"Players found: {len(g.get('players', []))}")

        # Show first few players
        for p in g.get('players', [])[:3]:
            status = "✓" if p['played'] else "DNP"
            print(f"  [{status}] {p['name']} ({p['team']}) - {p['pts']}pts")

if __name__ == "__main__":
    main()
