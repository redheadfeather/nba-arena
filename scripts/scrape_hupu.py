#!/usr/bin/env python3
"""
Scrape NBA game boxscores from Hupu (虎扑).
Used as fallback when Basketball Reference doesn't have data yet.
"""
import urllib.request
import re
import json
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
os.makedirs(DATA_DIR, exist_ok=True)

# Team display names - same as server.py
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

# Reverse mapping: Chinese name to abbreviation
CN_TO_ABBR = {cn: abbr for abbr, (cn, en) in TEAM_DISPLAY.items()}

# Translation dict for Chinese player names
import sys as _sys
_sys.path.insert(0, DATA_DIR)
try:
    from player_names_cn import PLAYER_NAMES_CN
except:
    PLAYER_NAMES_CN = {}

def translate_name_to_en(name):
    """Translate Chinese player name to English."""
    if not name:
        return name
    for en, cn in PLAYER_NAMES_CN.items():
        if cn == name or en == name:
            return en
    return name

def get_game_ids_for_date(date_str):
    """Get Hupu game IDs for a given date (format: YYYYMMDD).

    Hupu game IDs are found on the schedule page.
    This requires knowing which date to query.

    Returns list of game IDs found on that date.
    """
    # The schedule page lists all games
    url = 'https://nba.hupu.com/games'
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=15)

        # Hupu uses GB2312/GBK encoding
        content = resp.read()
        try:
            html = content.decode('utf-8')
        except:
            try:
                html = content.decode('gb2312')
            except:
                html = content.decode('gbk', errors='replace')

        # Find games matching the date
        # Date format in page: 2026年03月19日
        year = date_str[:4]
        month = date_str[4:6]
        day = date_str[6:8]
        date_cn = f"{year}年{month}月{day}日"

        # Extract game IDs from boxscore links
        pattern = r'/games/boxscore/(\d+)'
        game_ids = re.findall(pattern, html)

        return list(set(game_ids))
    except Exception as e:
        print(f"Error fetching game IDs: {e}")
        return []


def scrape_hupu_boxscore(game_id):
    """Scrape player stats for a game from Hupu.

    URL format: https://nba.hupu.com/games/boxscore/{game_id}
    """
    url = f'https://nba.hupu.com/games/boxscore/{game_id}'

    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=15)
        content = resp.read()

        # Try UTF-8 first, then GBK/GB2312
        try:
            html = content.decode('utf-8')
        except:
            try:
                html = content.decode('gb2312')
            except:
                html = content.decode('gbk', errors='replace')

        return parse_hupu_html(html, game_id)
    except Exception as e:
        print(f"Error scraping Hupu game {game_id}: {e}")
        return None


def parse_hupu_html(html, game_id):
    """Parse Hupu boxscore HTML to extract game data."""
    from html.parser import HTMLParser

    class HupuParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.players = []
            self.current_team = None
            self.current_pos = None
            self.in_player_table = False
            self.in_player_row = False
            self.current_row_cells = []
            self.current_cell_data = ""
            self.current_a_href = None
            self.player_name = None
            self.stats = {}
            self.stat_keys = ['minutes', 'fg', 'three_pt', 'ft', 'off_reb', 'def_reb', 'reb', 'ast', 'foul', 'stl', 'turnover', 'blk', 'pts', 'plus_minus']
            self.current_stat_idx = -1
            self.away_team_cn = ""
            self.home_team_cn = ""
            self.away_score = ""
            self.home_score = ""
            self.game_date = ""
            self.away_id = ""
            self.home_id = ""

        def handle_starttag(self, tag, attrs):
            attrs_dict = dict(attrs)

            # Detect team names and scores from window.GM
            if tag == 'script':
                if 'match_id' in attrs_dict.get('src', ''):
                    return
                # Check for GM object in script content - we need to look at text

            # Get team info from title
            if tag == 'title':
                pass

            # Detect player table
            if 'id' in attrs_dict:
                if attrs_dict['id'] == 'J_away_content':
                    self.in_player_table = True
                    self.current_team = 'away'
                elif attrs_dict['id'] == 'J_home_content':
                    self.in_player_table = True
                    self.current_team = 'home'

            # In player table rows
            if self.in_player_table:
                if tag == 'tr' and 'style' in attrs_dict:
                    self.in_player_row = True
                    self.current_row_cells = []
                    self.stats = {}
                    self.current_stat_idx = -1

                if self.in_player_row:
                    if tag == 'a' and 'href' in attrs_dict:
                        self.current_a_href = attrs_dict['href']

        def handle_data(self, data):
            data = data.strip()
            if not data:
                return

            # Check for team names in the GM script
            if 'away_name' in data or 'home_name' in data:
                # Extract from window.GM object
                away_match = re.search(r'away_name:\s*["\']([^"\']+)["\']', data)
                home_match = re.search(r'home_name:\s*["\']([^"\']+)["\']', data)
                id_match = re.search(r'match_id:\s*["\'](\d+)["\']', data)

                if away_match:
                    self.away_team_cn = away_match.group(1)
                if home_match:
                    self.home_team_cn = home_match.group(1)
                if id_match:
                    self.game_date = id_match.group(1)

            # Check for quarter scores
            if 'item-away-total' in data or 'item-home-total' in data:
                pass

            if self.in_player_row:
                self.current_row_cells.append(data)

                # Track which stat we're on (stat_keys has 14 items, indices 0-13)
                if self.current_stat_idx < len(self.stat_keys):
                    self.current_stat_idx += 1
                    key = self.stat_keys[self.current_stat_idx]
                    self.stats[key] = data

        def handle_endtag(self, tag):
            if tag == 'tr' and self.in_player_row:
                # Process the completed row
                self.process_player_row()
                self.in_player_row = False
                self.current_row_cells = []

            if tag == 'table' and self.in_player_table:
                self.in_player_table = False

        def process_player_row(self):
            if not self.current_row_cells or len(self.current_row_cells) < 3:
                return

            # First cell has player name (may be in link)
            first_cell = self.current_row_cells[0]

            # Skip header-like rows
            if first_cell in ['首发', '替补', '球员', '合计'] or '时间' in first_cell:
                return

            # Skip total rows
            if '合计' in first_cell:
                return

            # Extract name - could be directly in first_cell or we need to look at link
            name = first_cell

            # Position is second cell
            pos = self.current_row_cells[1] if len(self.current_row_cells) > 1 else ''

            # Stats start from index 2 (after position)
            # Table columns: 名字, 位置, 时间, 投篮, 3分, 罚球, 前场, 后场, 篮板, 助攻, 犯规, 抢断, 失误, 封盖, 得分, +/-
            stats_data = self.current_row_cells[2:]

            if len(stats_data) >= 14:
                player = {
                    'name_cn': name,
                    'name_en': translate_name_to_en(name),
                    'pos': pos,
                    'team': self.home_team_cn if self.current_team == 'home' else self.away_team_cn,
                    'team_abbr': CN_TO_ABBR.get(self.home_team_cn if self.current_team == 'home' else self.away_team_cn, ''),
                    'played': True,
                    'min': stats_data[0] if len(stats_data) > 0 else '',
                    'fg': stats_data[1] if len(stats_data) > 1 else '',
                    'three_pt': stats_data[2] if len(stats_data) > 2 else '',
                    'ft': stats_data[3] if len(stats_data) > 3 else '',
                    'off_reb': stats_data[4] if len(stats_data) > 4 else '',
                    'def_reb': stats_data[5] if len(stats_data) > 5 else '',
                    'reb': stats_data[6] if len(stats_data) > 6 else '',
                    'ast': stats_data[7] if len(stats_data) > 7 else '',
                    'foul': stats_data[8] if len(stats_data) > 8 else '',
                    'stl': stats_data[9] if len(stats_data) > 9 else '',
                    'turnover': stats_data[10] if len(stats_data) > 10 else '',
                    'blk': stats_data[11] if len(stats_data) > 11 else '',
                    'pts': stats_data[12] if len(stats_data) > 12 else '',
                    'plus_minus': stats_data[13] if len(stats_data) > 13 else '',
                }
                self.players.append(player)

    parser = HupuParser()
    parser.feed(html)

    if not parser.players:
        return None

    return {
        'game_id': game_id,
        'title': f"{parser.away_team_cn} vs {parser.home_team_cn}" if parser.away_team_cn and parser.home_team_cn else '',
        'teams': [
            {'name': parser.away_team_cn, 'abbr': CN_TO_ABBR.get(parser.away_team_cn, '')},
            {'name': parser.home_team_cn, 'abbr': CN_TO_ABBR.get(parser.home_team_cn, '')},
        ] if parser.away_team_cn and parser.home_team_cn else [],
        'away_score': parser.away_score,
        'home_score': parser.home_score,
        'players': parser.players,
    }


def get_hupu_games_for_date(date_str):
    """Get all games from Hupu for a given date.

    date_str: format YYYYMMDD (Beijing date)
    Uses parallel requests for speed.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    url = 'https://nba.hupu.com/games'

    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=15)
        content = resp.read()

        try:
            html = content.decode('utf-8')
        except:
            try:
                html = content.decode('gb2312')
            except:
                html = content.decode('gbk', errors='replace')

        # Find all game IDs
        unique_ids = list(set(re.findall(r'/games/boxscore/(\d+)', html)))[:10]

        # Fetch all games in parallel (threads)
        games = []
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_gid = {executor.submit(scrape_hupu_boxscore, gid): gid for gid in unique_ids}
            for future in as_completed(future_to_gid):
                try:
                    game_data = future.result()
                    if game_data and game_data.get('players'):
                        games.append(game_data)
                except Exception as e:
                    pass

        return games

    except Exception as e:
        print(f"Error getting Hupu games for date {date_str}: {e}")
        return []


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')

    # Test scraping a known game
    print("Testing Hupu scraper with game 168448 (雷霆 vs 篮网)...")
    data = scrape_hupu_boxscore('168448')

    if data:
        print(f"\nGame: {data['title']}")
        print(f"Teams: {[t['name'] for t in data['teams']]}")
        print(f"Players found: {len(data['players'])}")
        for p in data['players'][:5]:
            print(f"  {p['name_cn']} ({p.get('team', '')}): {p.get('pts', '?')} pts, {p.get('reb', '?')} reb, {p.get('ast', '?')} ast")
    else:
        print("Failed to scrape game data")