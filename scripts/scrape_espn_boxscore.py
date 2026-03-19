#!/usr/bin/env python3
"""
Scrape NBA game boxscores from ESPN.
Used for live games when Basketball Reference doesn't have the data yet.
"""
from playwright.sync_api import sync_playwright
import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
os.makedirs(DATA_DIR, exist_ok=True)

# Team display names
TEAM_DISPLAY = {
    'MIA': ('热火', 'Heat'), 'CHO': ('黄蜂', 'Hornets'),
    'OKC': ('雷霆', 'Thunder'), 'ORL': ('魔术', 'Magic'),
    'DET': ('活塞', 'Pistons'), 'WAS': ('奇才', 'Wizards'),
    'IND': ('步行者', 'Pacers'), 'NYK': ('尼克斯', 'Knicks'),
    'CLE': ('骑士', 'Cavaliers'), 'MIL': ('雄鹿', 'Bucks'),
    'PHO': ('太阳', 'Suns'), 'MIN': ('森林狼', 'Timberwolves'),
    'PHI': ('76人', '76ers'), 'DEN': ('掘金', 'Nuggets'),
    'SAS': ('马刺', 'Spurs'), 'SAC': ('国王', 'Kings'),
    'CHI': ('公牛', 'Bulls'), 'BOS': ('凯尔特人', 'Celtics'),
    'GSW': ('勇士', 'Warriors'), 'LAL': ('湖人', 'Lakers'),
    'DAL': ('独行侠', 'Mavericks'), 'HOU': ('火箭', 'Rockets'),
    'MEM': ('灰熊', 'Grizzlies'), 'NOP': ('鹈鹕', 'Pelicans'),
    'UTA': ('爵士', 'Jazz'), 'POR': ('开拓者', 'Blazers'),
    'LAC': ('快船', 'Clippers'), 'ATL': ('老鹰', 'Hawks'),
    'BRK': ('篮网', 'Nets'), 'TOR': ('猛龙', 'Raptors'),
    'CHA': ('黄蜂', 'Hornets'),
}

# Translation dict
import sys as _sys
_sys.path.insert(0, DATA_DIR)
try:
    from player_names_cn import PLAYER_NAMES_CN
except:
    PLAYER_NAMES_CN = {}

def translate_name(name):
    if not name:
        return name
    name = name.strip()
    if name in PLAYER_NAMES_CN:
        return PLAYER_NAMES_CN[name]
    for eng, cn in PLAYER_NAMES_CN.items():
        eng_clean = eng.replace(' Jr.', '').replace(' Sr.', '').replace(' III', '').replace(' II', '')
        name_clean = name.replace(' Jr.', '').replace(' Sr.', '').replace(' III', '').replace(' II', '')
        if eng_clean in name_clean or name_clean in eng_clean:
            return cn
    return name

def get_live_game_ids():
    """Get IDs of games that are currently live from ESPN scoreboard."""
    import urllib.request
    url = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read())
        events = data.get('events', [])
        live_ids = []
        for e in events:
            status = e.get('status', {}).get('type', {}).get('name')
            if status == 'STATUS_IN_PROGRESS':
                live_ids.append(e.get('id'))
        return live_ids
    except:
        return []


def scrape_espn_boxscore(game_id):
    """Scrape player stats for a game from ESPN.

    Note: ESPN's boxscore stats are loaded via JavaScript and may not be
    available in headless mode. This function extracts what's available:
    - Team names and scores from the page title
    - Player names from the table structure
    """
    url = f'https://www.espn.com/nba/boxscore/_/gameId/{game_id}'

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()
        page.goto(url, timeout=60000, wait_until='networkidle')
        page.wait_for_timeout(3000)

        title = page.title()
        result = {
            'game_id': game_id,
            'title': title,
            'teams': [],
            'players': []
        }

        # Extract teams and scores from title
        # Format: "Lakers 124-116 Rockets (Mar 18, 2026) Box Score - ESPN"
        score_match = re.match(r'([A-Za-z\s]+)\s+(\d+)-(\d+)\s+([A-Za-z\s]+)', title)
        away_team = ''
        home_team = ''
        away_score = ''
        home_score = ''
        if score_match:
            away_team = score_match.group(1).strip()
            away_score = score_match.group(2)
            home_score = score_match.group(3)
            home_team = score_match.group(4).strip()

        # Map team names to abbreviations
        TEAM_NAME_TO_ABBR = {
            'Lakers': 'LAL', 'LA Lakers': 'LAL',
            'Rockets': 'HOU', 'Houston Rockets': 'HOU',
            'Warriors': 'GSW', 'Golden State Warriors': 'GSW',
            'Celtics': 'BOS', 'Boston Celtics': 'BOS',
            'Heat': 'MIA', 'Miami Heat': 'MIA',
            'Nuggets': 'DEN', 'Denver Nuggets': 'DEN',
            'Bucks': 'MIL', 'Milwaukee Bucks': 'MIL',
            'Clippers': 'LAC', 'LA Clippers': 'LAC',
            'Suns': 'PHO', 'Phoenix Suns': 'PHO',
            'Mavericks': 'DAL', 'Dallas Mavericks': 'DAL',
            'Cavaliers': 'CLE', 'Cleveland Cavaliers': 'CLE',
            'Celtics': 'BOS', 'Boston Celtics': 'BOS',
            '76ers': 'PHI', 'Philadelphia 76ers': 'PHI',
            'Thunder': 'OKC', 'Oklahoma City Thunder': 'OKC',
            'Kings': 'SAC', 'Sacramento Kings': 'SAC',
            'Spurs': 'SAS', 'San Antonio Spurs': 'SAS',
            'Bulls': 'CHI', 'Chicago Bulls': 'CHI',
            'Hornets': 'CHO', 'Charlotte Hornets': 'CHO',
            'Pelicans': 'NOP', 'New Orleans Pelicans': 'NOP',
            'Raptors': 'TOR', 'Toronto Raptors': 'TOR',
            'Timberwolves': 'MIN', 'Minnesota Timberwolves': 'MIN',
            'Nets': 'BRK', 'Brooklyn Nets': 'BRK',
            'Magic': 'ORL', 'Orlando Magic': 'ORL',
            'Pacers': 'IND', 'Indiana Pacers': 'IND',
            'Pistons': 'DET', 'Detroit Pistons': 'DET',
            'Wizards': 'WAS', 'Washington Wizards': 'WAS',
            'Hawks': 'ATL', 'Atlanta Hawks': 'ATL',
            'Grizzlies': 'MEM', 'Memphis Grizzlies': 'MEM',
            'Knicks': 'NYK', 'New York Knicks': 'NYK',
            'Blazers': 'POR', 'Portland Trail Blazers': 'POR',
            'Jazz': 'UTA', 'Utah Jazz': 'UTA',
        }

        away_abbr = TEAM_NAME_TO_ABBR.get(away_team, '')
        home_abbr = TEAM_NAME_TO_ABBR.get(home_team, '')

        if away_abbr and home_abbr:
            result['teams'] = [
                {'name': TEAM_DISPLAY.get(away_abbr, (away_team, away_team))[0], 'abbr': away_abbr},
                {'name': TEAM_DISPLAY.get(home_abbr, (home_team, home_team))[0], 'abbr': home_abbr},
            ]
            result['away_score'] = away_score
            result['home_score'] = home_score

        # Get player names from the tables
        # ESPN uses table structure with tr[data-idx]
        stat_rows = page.locator('tr[data-idx]').all()

        # Tables 1 and 3 appear to be the two teams' basic stats
        tables = page.locator('table').all()

        current_team_abbr = away_abbr
        current_team_name = TEAM_DISPLAY.get(away_abbr, (away_team, away_team))[0]

        for idx, row in enumerate(stat_rows):
            row_idx = row.get_attribute('data-idx')
            cells = row.locator('td').all()

            if not cells or len(cells) == 0:
                continue

            # First cell has player name
            first_cell = cells[0]
            name_text = first_cell.text_content().strip()

            if not name_text or len(name_text) < 2:
                continue

            # Skip header rows
            if 'starters' in name_text.lower() or 'bench' in name_text.lower() or 'totals' in name_text.lower():
                # Determine which team based on section
                if 'starters' in name_text.lower() or 'bench' in name_text.lower():
                    # Check if we're in the second team's section
                    if idx > 20:  # Rough estimate of first team's rows
                        current_team_abbr = home_abbr
                        current_team_name = TEAM_DISPLAY.get(home_abbr, (home_team, home_team))[0]
                continue

            # Parse name - format is "FullNameShort Name#number"
            # e.g., "LeBron JamesL. James#23"
            name_parts = re.match(r'^([A-Z][a-z]+(?:\s+[A-Z][a-z\.]+(?:\s+[A-Z][a-z]+)*)?)', name_text)
            if name_parts:
                full_name = name_parts.group(1).strip()
            else:
                # Fallback: clean up the text
                full_name = name_text.split()[0] if name_text.split() else name_text
                if len(name_text.split()) > 1:
                    full_name += ' ' + name_text.split()[-1].replace('#', '')

            # Skip if already processed
            if any(p.get('name_en') == full_name for p in result['players']):
                continue

            # Skip if name is too short or looks like garbage
            if len(full_name) < 4:
                continue

            # Try to find stats from other cells
            # ESPN stats are in the same row but might be in nested elements
            stats = {}
            cell_texts = [c.text_content().strip() for c in cells]
            if len(cell_texts) > 1:
                # Try to map cell texts to stats
                for i, text in enumerate(cell_texts):
                    if text and text != first_cell.text_content().strip():
                        # This might be a stat value
                        pass

            player = {
                'name_en': full_name,
                'name_cn': translate_name(full_name),
                'team': TEAM_DISPLAY.get(current_team_abbr, (current_team_abbr, current_team_abbr))[0],
                'team_abbr': current_team_abbr,
                'played': True,  # If they're listed, they played
            }

            # Try to extract stats from the row's inner HTML if available
            # Stats might be in data attributes or nested spans
            row_html = row.inner_html()
            stat_matches = re.findall(r'(\d+)\s*pt', row_html, re.IGNORECASE)
            if stat_matches:
                stats['pts'] = stat_matches[0]

            player.update(stats)
            result['players'].append(player)

        browser.close()

    return result


def get_live_games_with_stats():
    """Get all live games with player stats."""
    live_ids = get_live_game_ids()
    if not live_ids:
        return []

    games = []
    for game_id in live_ids:
        try:
            data = scrape_espn_boxscore(game_id)
            if data and data.get('players'):
                games.append(data)
        except Exception as e:
            print(f"Error scraping game {game_id}: {e}")

    return games


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')

    print("Checking for live games...")
    live_ids = get_live_game_ids()
    print(f"Found {len(live_ids)} live game(s)")

    for gid in live_ids:
        data = scrape_espn_boxscore(gid)
        print(f"\nGame: {data['title']}")
        print(f"Teams: {[t['name'] for t in data['teams']]}")
        print(f"Players: {len(data['players'])}")
        for p in data['players'][:3]:
            print(f"  {p['name_en']} ({p['team']}): {p.get('pts','?')} pts")
