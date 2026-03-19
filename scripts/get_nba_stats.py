"""
Scrape NBA player data from ESPN for a specific date using Firefox.
"""
from playwright.sync_api import sync_playwright
from datetime import datetime, timedelta
import json
import sys

def get_nba_player_stats(date_str=None):
    if date_str is None:
        yesterday = datetime.now() - timedelta(days=1)
        date_str = yesterday.strftime("%Y%m%d")  # ESPN format: 20260317

    print(f"Fetching NBA player stats for {date_str}...")

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()

        # Go to ESPN scoreboard for the date
        url = f"https://www.espn.com/nba/scoreboard/_/date/{date_str}"
        print(f"Loading: {url}")

        # Try multiple times with retries
        for attempt in range(3):
            try:
                page.goto(url, timeout=60000)
                page.wait_for_load_state('domcontentloaded', timeout=30000)
                page.wait_for_timeout(3000)
                print(f"Page loaded on attempt {attempt + 1}")
                break
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {e}")
                if attempt == 2:
                    print("All attempts failed")
                    browser.close()
                    return None

        # Save screenshot of scoreboard
        page.screenshot(path=f'espn_scoreboard_{date_str}.png', full_page=False)
        print(f"Screenshot saved: espn_scoreboard_{date_str}.png")

        # Get unique game IDs
        game_ids = set()
        game_links = page.locator('a[href*="/nba/game/_/gameId/"]').all()
        print(f"Found {len(game_links)} game links")

        for link in game_links:
            try:
                href = link.get_attribute('href')
                if href:
                    # Extract gameId from URL
                    parts = href.split('/gameId/')
                    if len(parts) > 1:
                        game_id = parts[1].split('/')[0]
                        game_ids.add(game_id)
            except:
                continue

        game_ids = list(game_ids)
        print(f"Unique game IDs: {len(game_ids)}")
        print(f"Game IDs: {game_ids}")

        all_games_data = {
            'date': date_str,
            'games': []
        }

        # Visit each game page to get player stats
        for game_id in game_ids[:5]:  # Limit to 5 games
            print(f"\n--- Processing game: {game_id} ---")
            try:
                game_url = f"https://www.espn.com/nba/game/_/gameId/{game_id}"
                page.goto(game_url, timeout=30000)
                page.wait_for_load_state('networkidle', timeout=30000)
                page.wait_for_timeout(2000)

                # Get game title/info
                try:
                    home_team = page.locator('.home-team .team-name').text_content()
                    away_team = page.locator('.away-team .team-name').text_content()
                    game_info = f"{away_team} @ {home_team}"
                except:
                    game_info = f"Game {game_id}"

                print(f"Game: {game_info}")

                # Look for player stats
                # ESPN has the boxscore section
                player_stats = []

                # Try to find the boxscore link
                try:
                    boxscore_link = page.locator('a[href*="boxscore"]').first
                    if boxscore_link:
                        boxscore_url = boxscore_link.get_attribute('href')
                        if boxscore_url and 'boxscore' in boxscore_url:
                            full_url = f"https://www.espn.com{boxscore_url}"
                            print(f"  Going to boxscore: {full_url}")
                            page.goto(full_url, timeout=30000)
                            page.wait_for_load_state('networkidle', timeout=30000)
                            page.wait_for_timeout(2000)
                except Exception as e:
                    print(f"  Could not find boxscore link: {e}")

                # Now extract player data from table
                game_players = []

                # Try to find player rows
                player_rows = page.locator('.player-name').all()
                print(f"  Found {len(player_rows)} player rows")

                for player_row in player_rows[:20]:  # Limit to 20 players per team
                    try:
                        name = player_row.text_content()
                        # Navigate to parent row to get stats
                        parent = player_row.locator('..')
                        cells = parent.locator('td').all_text_contents()

                        if name and len(name.strip()) > 0:
                            game_players.append({
                                'name': name.strip(),
                                'stats': [c.strip() for c in cells if c.strip()]
                            })
                    except:
                        continue

                game_data = {
                    'game_id': game_id,
                    'game_info': game_info,
                    'players': game_players[:20]  # Limit players
                }

                all_games_data['games'].append(game_data)
                print(f"  Extracted {len(game_players)} player entries")

                # Save progress after each game
                with open(f'nba_player_stats_{date_str}.json', 'w', encoding='utf-8') as f:
                    json.dump(all_games_data, f, ensure_ascii=False, indent=2)

            except Exception as e:
                print(f"  Error processing game {game_id}: {e}")
                continue

        # Final save
        output_file = f'nba_player_stats_{date_str}.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_games_data, f, ensure_ascii=False, indent=2)

        print(f"\n=== Data saved to: {output_file} ===")
        print(json.dumps(all_games_data, ensure_ascii=False, indent=2)[:3000])

        browser.close()
        return all_games_data

if __name__ == "__main__":
    date = sys.argv[1] if len(sys.argv) > 1 else None
    get_nba_player_stats(date)
