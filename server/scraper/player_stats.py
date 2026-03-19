#!/usr/bin/env python3
"""
Player Career Stats Scraper for Basketball Reference
"""
import os
import re
import json
import time
import hashlib
import threading
from playwright.sync_api import sync_playwright

# Project root is 3 levels up from this file (server/scraper/player_stats.py)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE_DIR = os.path.join(BASE_DIR, 'data', 'player_cache')
os.makedirs(CACHE_DIR, exist_ok=True)

# Rate limiting: track last request time to avoid 429 errors
_rate_limit_lock = threading.Lock()
_last_request_time = 0
_MIN_REQUEST_INTERVAL = 3  # seconds between requests to BBR

# Note: Translation is handled by the frontend using player_names_cn.py
# This scraper returns English names only

# Column indices for per_game_stats table (0=Season, 1=Age, 2=Team, etc.)
PER_GAME_COLS = ['Season', 'Age', 'Team', 'Lg', 'Pos', 'G', 'GS', 'MP',
                 'FG', 'FGA', 'FG%', '3P', '3PA', '3P%', '2P', '2PA', '2P%',
                 'eFG%', 'FT', 'FTA', 'FT%', 'ORB', 'DRB', 'TRB', 'AST',
                 'STL', 'BLK', 'TOV', 'PF', 'PTS', 'Awards']

TOTALS_COLS = ['Season', 'Age', 'Team', 'Lg', 'Pos', 'G', 'GS', 'MP',
               'FG', 'FGA', 'FG%', '3P', '3PA', '3P%', '2P', '2PA', '2P%',
               'eFG%', 'FT', 'FTA', 'FT%', 'ORB', 'DRB', 'TRB', 'AST',
               'STL', 'BLK', 'TOV', 'PF', 'PTS', 'Trp-Dbl', 'Awards']

ADVANCED_COLS = ['Season', 'Age', 'Team', 'Lg', 'Pos', 'G', 'MP', 'PER',
                 'TS%', '3PAr', 'FTr', 'ORB%', 'DRB%', 'TRB%', 'AST%',
                 'STL%', 'BLK%', 'TOV%', 'USG%', 'OWS', 'DWS', 'WS',
                 'WS/40', 'OBPM', 'DBPM', 'BPM', 'VORP']


def build_player_url(player_name):
    """Build basketball-reference URL from player name."""
    name = player_name.strip()
    for suffix in [' Jr.', ' Sr.', ' III', ' II', ' IV']:
        if suffix in name:
            name = name.replace(suffix, '')

    parts = name.split()
    if len(parts) < 2:
        return None

    first_name = parts[0]
    last_name = parts[-1]
    first_letter = last_name[0].lower()
    last_part = last_name[:5].lower()
    first_part = first_name[:2].lower()

    return f"https://www.basketball-reference.com/players/{first_letter}/{last_part}{first_part}01.html"


def scrape_player_page(page, url, progress_callback=None):
    """Scrape all data from a player's page.

    Args:
        page: Playwright page object
        url: URL to scrape
        progress_callback: Optional callback(stage, progress) for progress updates
                          Stages: 'connecting', 'loading', 'parsing', 'saving'
                          Progress: 0-100
    """
    global _last_request_time

    def report(stage, progress, message):
        if progress_callback:
            progress_callback(stage, progress, message)

    # Rate limiting: wait before making request
    report('connecting', 5, '等待服务器响应...')
    with _rate_limit_lock:
        now = time.time()
        elapsed = now - _last_request_time
        if elapsed < _MIN_REQUEST_INTERVAL:
            time.sleep(_MIN_REQUEST_INTERVAL - elapsed)
        _last_request_time = time.time()

    # Retry logic for rate limiting (429 errors)
    max_retries = 3
    for attempt in range(max_retries):
        try:
            report('connecting', 10 + attempt * 5, f'正在连接BBR (尝试 {attempt + 1}/3)...')
            response = page.goto(url, timeout=15000)
            # Check if we got rate limited
            if response and response.status == 429:
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 5  # 5, 10, 15 seconds
                    report('connecting', 10 + attempt * 5, f'被限流，等待 {wait_time}秒后重试...')
                    time.sleep(wait_time)
                    continue
                else:
                    report('error', 0, 'BBR限流，请稍后再试')
                    return None  # Give up after retries
            break
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(2)
                continue
            raise

    report('loading', 25, '页面加载中...')
    page.wait_for_load_state('domcontentloaded', timeout=10000)
    page.wait_for_timeout(500)  # Increased wait for rate limiting

    report('loading', 35, '页面已加载，开始解析数据...')

    result = {
        'meta': {},
        'per_game': [],
        'totals': [],
        'playoffs_per_game': [],
        'playoffs_totals': [],
        'advanced': [],
        'playoffs_advanced': [],
        'salaries': [],
        'awards': [],
    }

    # === META INFO ===
    # Name
    try:
        h1 = page.locator('h1').first
        h1_text = h1.text_content().strip()
        # Validate - if page shows rate limit or error, abort
        if not h1_text or 'rate limit' in h1_text.lower() or 'error' in h1_text.lower():
            return None
        # Check if h1 contains a URL (indicates page didn't load correctly)
        if 'www.' in h1_text.lower() or '.com' in h1_text.lower() or 'basketball-reference' in h1_text.lower():
            return None
        result['meta']['name_en'] = h1_text
    except:
        result['meta']['name_en'] = ''

    # Position
    try:
        for p in page.locator('#meta p').all():
            txt = p.text_content()
            if 'Position:' in txt:
                pos = txt.split('Position:')[1].split('▪')[0].strip()
                result['meta']['position'] = pos
                break
    except:
        pass

    # Height/Weight
    try:
        for p in page.locator('#meta p').all():
            txt = p.text_content()
            if 'lb' in txt or 'kg' in txt:
                result['meta']['body'] = txt.strip()
                break
    except:
        pass

    # Birth
    try:
        for p in page.locator('#meta p').all():
            txt = p.text_content()
            if 'Born:' in txt:
                match = re.search(r'Born:\s*.*?(\w+\s+\d+,\s+\d+)', txt, re.DOTALL)
                if match:
                    result['meta']['birth'] = match.group(1).strip()
                break
    except:
        pass

    # Draft
    try:
        for p in page.locator('#meta p').all():
            txt = p.text_content()
            if 'Draft:' in txt:
                result['meta']['draft'] = txt.strip()
                break
    except:
        pass

    # Experience
    try:
        for p in page.locator('#meta p').all():
            txt = p.text_content()
            if 'Experience:' in txt:
                result['meta']['experience'] = txt.split('Experience:')[1].strip()
                break
    except:
        pass

    # === PER GAME STATS ===
    report('parsing', 40, '解析生涯场均数据...')
    _parse_stats_table(page, '#per_game_stats', PER_GAME_COLS, result['per_game'])

    # === TOTALS STATS ===
    report('parsing', 50, '解析生涯总数据...')
    _parse_stats_table(page, '#totals_stats', TOTALS_COLS, result['totals'])

    # === PLAYOFFS PER GAME ===
    report('parsing', 55, '解析季后赛场均数据...')
    _parse_stats_table(page, '#per_game_stats_post', PER_GAME_COLS, result['playoffs_per_game'])

    # === PLAYOFFS TOTALS ===
    report('parsing', 60, '解析季后赛总数据...')
    _parse_stats_table(page, '#totals_stats_post', TOTALS_COLS, result['playoffs_totals'])

    # === ADVANCED STATS ===
    report('parsing', 65, '解析高级数据...')
    _parse_stats_table(page, '#advanced', ADVANCED_COLS, result['advanced'])

    # === PLAYOFFS ADVANCED ===
    report('parsing', 70, '解析季后赛高级数据...')
    _parse_stats_table(page, '#advanced_post', ADVANCED_COLS, result['playoffs_advanced'])

    # === SALARIES ===
    report('parsing', 75, '解析薪资数据...')
    try:
        sal_table = page.locator('#all_salaries')
        if sal_table.count() > 0:
            # Use batch extraction
            salaries_data = page.evaluate("""
                () => {
                    const table = document.querySelector('#all_salaries');
                    if (!table) return [];
                    const rows = table.querySelectorAll('tbody tr');
                    const result = [];
                    for (const row of rows) {
                        if (row.classList.contains('thead')) continue;
                        const cells = row.querySelectorAll('td');
                        if (cells.length >= 3) {
                            const season = cells[0].textContent.trim();
                            const team = cells[1].textContent.trim();
                            const salary = cells[2].textContent.trim();
                            if (season && salary && salary !== 'Salary') {
                                result.push({season, team, salary});
                            }
                        }
                    }
                    return result;
                }
            """)
            for s in salaries_data:
                result['salaries'].append(s)
    except:
        pass

    # === AWARDS ===
    report('parsing', 80, '解析荣誉数据...')
    try:
        awards_table = page.locator('#all_awards')
        if awards_table.count() > 0:
            # Use batch extraction
            awards_data = page.evaluate("""
                () => {
                    const table = document.querySelector('#all_awards');
                    if (!table) return [];
                    const rows = table.querySelectorAll('tbody tr');
                    const result = [];
                    for (const row of rows) {
                        const cells = row.querySelectorAll('td');
                        if (cells.length >= 2) {
                            result.push({
                                award: cells[0].textContent.trim(),
                                year: cells[1].textContent.trim()
                            });
                        }
                    }
                    return result;
                }
            """)
            for a in awards_data:
                if a['award'] and a['year']:
                    result['awards'].append(a)
    except:
        pass

    report('saving', 90, '保存数据到缓存...')

    return result


def _parse_stats_table(page, table_id, col_names, dest_list):
    """Parse a stats table into a list of dicts using batch extraction."""
    try:
        table = page.locator(table_id)
        if table.count() == 0:
            return

        # Use JavaScript to extract all rows at once (much faster than individual calls)
        js_code = f"""
            () => {{
                const table = document.querySelector('{table_id}');
                if (!table) return [];
                const rows = table.querySelectorAll('tbody tr');
                const result = [];
                for (const row of rows) {{
                    if (row.classList.contains('thead') || row.classList.contains('over_header')) continue;
                    const th = row.querySelector('th');
                    const thLink = th ? th.querySelector('a') : null;
                    const season = thLink ? thLink.textContent : (th ? th.textContent : '');
                    if (!season || season.toLowerCase() === 'season') continue;
                    const cells = row.querySelectorAll('td');
                    const cellData = [];
                    for (const cell of cells) {{
                        cellData.push(cell.textContent.trim());
                    }}
                    result.push({{season: season.trim(), cells: cellData}});
                }}
                return result;
            }}
        """

        rows_data = page.evaluate(js_code)

        for row_data in rows_data:
            cells = row_data['cells']
            if len(cells) < len(col_names) - 1:
                continue

            season = row_data['season']
            parsed = {'season': season}
            for i, cell_text in enumerate(cells):
                if i < len(col_names) - 1:
                    parsed[col_names[i + 1]] = cell_text

            dest_list.append(parsed)
    except:
        pass


def calculate_career_totals(per_game_list):
    """Calculate career totals from per-game stats."""
    if not per_game_list:
        return {}

    totals = {'seasons': len(per_game_list), 'games': 0, 'points': 0,
              'rebounds': 0, 'assists': 0, 'steals': 0, 'blocks': 0,
              'fgm': 0, 'fga': 0, 'three_pm': 0, 'three_pa': 0, 'ftm': 0, 'fta': 0}

    for s in per_game_list:
        try:
            g = int(s.get('G', 0) or 0)
            totals['games'] += g
            totals['points'] += float(s.get('PTS', 0) or 0) * g
            totals['rebounds'] += float(s.get('TRB', 0) or 0) * g
            totals['assists'] += float(s.get('AST', 0) or 0) * g
            totals['steals'] += float(s.get('STL', 0) or 0) * g
            totals['blocks'] += float(s.get('BLK', 0) or 0) * g
            totals['fgm'] += float(s.get('FG', 0) or 0) * g
            totals['fga'] += float(s.get('FGA', 0) or 0) * g
            totals['three_pm'] += float(s.get('3P', 0) or 0) * g
            totals['three_pa'] += float(s.get('3PA', 0) or 0) * g
            totals['ftm'] += float(s.get('FT', 0) or 0) * g
            totals['fta'] += float(s.get('FTA', 0) or 0) * g
        except:
            pass

    if totals['games'] > 0:
        totals['ppg'] = round(totals['points'] / totals['games'], 1)
        totals['rpg'] = round(totals['rebounds'] / totals['games'], 1)
        totals['apg'] = round(totals['assists'] / totals['games'], 1)
        totals['spg'] = round(totals['steals'] / totals['games'], 1)
        totals['bpg'] = round(totals['blocks'] / totals['games'], 1)
        totals['points'] = int(totals['points'])
        totals['rebounds'] = int(totals['rebounds'])
        totals['assists'] = int(totals['assists'])
        totals['steals'] = int(totals['steals'])
        totals['blocks'] = int(totals['blocks'])
        # Calculate shooting percentages
        if totals['fga'] > 0:
            totals['fg_pct'] = round(totals['fgm'] / totals['fga'], 3)
        if totals['three_pa'] > 0:
            totals['three_pct'] = round(totals['three_pm'] / totals['three_pa'], 3)
        if totals['fta'] > 0:
            totals['ft_pct'] = round(totals['ftm'] / totals['fta'], 3)

    return totals


# Award code mappings
AWARD_CODES = {
    'MVP': 'MVP',
    'DPOY': 'DPOY',
    'ROY': 'ROY',
    'AS': 'All-Star',
    'NBA1': 'All-NBA First Team',
    'NBA2': 'All-NBA Second Team',
    'NBA3': 'All-NBA Third Team',
    'DEF1': 'All-Defensive First Team',
    'DEF2': 'All-Defensive Second Team',
    'CPOY': 'Clutch Player of the Year',
    'MIP': 'Most Improved Player',
    'SMOY': 'Sixth Man of the Year',
    'OROY': 'Rookie of the Year',
}


def parse_awards(per_game_list):
    """Extract and parse awards from per_game stats."""
    awards = []
    for s in per_game_list:
        season = s.get('season', '')
        awards_str = s.get('Awards', '')
        if not awards_str:
            continue

        # Split by comma to get individual awards
        parts = awards_str.split(',')
        for part in parts:
            part = part.strip()
            if not part:
                continue

            # Parse award code and rank
            # e.g., "MVP-1" -> MVP rank 1, "AS" -> All-Star
            if '-' in part:
                code, rank = part.rsplit('-', 1)
                code = code.strip()
                rank = rank.strip()
            else:
                code = part
                rank = None

            full_name = AWARD_CODES.get(code, code)

            # Format display text
            if rank:
                ordinal = {1: 'st', 2: 'nd', 3: 'rd'}.get(int(rank) if rank.isdigit() else 0, 'th')
                display = f"{full_name} ({rank}{ordinal})"
            else:
                display = full_name

            awards.append({
                'season': season,
                'award': code,
                'display': display,
                'rank': rank
            })

    return awards


def scrape_player(name, force_refresh=False, progress_callback=None):
    """Main entry point: scrape a player's data.

    Args:
        name: Player name to search for
        force_refresh: If True, skip disk cache and fetch fresh data
        progress_callback: Optional callback(stage, progress, message) for progress updates
    """
    import time as _time

    def report(stage, progress, message):
        if progress_callback:
            progress_callback(stage, progress, message)
        print(f"[{_time.time()-_start:.1f}s] {stage}: {message}")

    _start = _time.time()

    url = build_player_url(name)
    if not url:
        return None, "Invalid player name"

    # Check disk cache (skip if force_refresh)
    cache_key = hashlib.md5(name.encode()).hexdigest()
    cache_file = os.path.join(CACHE_DIR, f"{cache_key}.json")

    # Check if cache exists and is less than 7 days old (skip if force_refresh)
    if not force_refresh and os.path.exists(cache_file):
        stat = os.stat(cache_file)
        age_hours = (time.time() - stat.st_mtime) / 3600
        if age_hours < 168:  # 7 days
            report('cached', 100, '从缓存加载')
            return json.load(open(cache_file, 'r', encoding='utf-8')), None, True  # True = from cache

    t0 = _time.time()
    report('launching', 5, '启动浏览器...')

    with sync_playwright() as p:
        t1 = _time.time()
        report('launching', 8, f'playwright创建成功，耗时 {t1-t0:.1f}s')
        browser = p.firefox.launch(headless=True)
        t2 = _time.time()
        report('launching', 10, f'firefox启动成功，耗时 {t2-t1:.1f}s')
        page = browser.new_page()

        try:
            data = scrape_player_page(page, url, progress_callback=report)
            if data is None:
                browser.close()
                return None, "无法获取球员数据，页面可能不存在或BBR限流中", False
        except Exception as e:
            browser.close()
            return None, f"Scraping failed: {e}", False

        t3 = _time.time()
        report('closing', 91, f'抓取完成，关闭浏览器...')
        browser.close()
        t4 = _time.time()
        report('closing', 92, f'浏览器已关闭，耗时 {t4-t3:.1f}s')

    report('saving', 93, '计算生涯数据...')

    # Calculate career totals
    data['career_totals'] = calculate_career_totals(data['per_game'])
    data['playoffs_career_totals'] = calculate_career_totals(data['playoffs_per_game'])

    # Parse awards from per_game stats
    data['awards'] = parse_awards(data['per_game'])

    # Save to cache
    report('saving', 95, '保存到缓存...')
    try:
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except:
        pass

    report('completed', 100, f'抓取完成，总耗时 {_time.time()-_start:.1f}s')
    return data, None, False  # False = fresh data


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) < 2:
        print("Usage: python player_stats.py <player_name>")
        sys.exit(1)

    name = ' '.join(sys.argv[1:])
    print(f"Fetching: {name}...")

    data, err = scrape_player(name)
    if err:
        print(f"Error: {err}")
        sys.exit(1)

    print(f"\n{'='*50}")
    print(f"Player: {data['meta'].get('name_en', 'N/A')}")
    print(f"Position: {data['meta'].get('position', 'N/A')}")
    print(f"Body: {data['meta'].get('body', 'N/A')}")
    print(f"Birth: {data['meta'].get('birth', 'N/A')}")
    print(f"Experience: {data['meta'].get('experience', 'N/A')}")
    print(f"\nSeasons: {len(data['per_game'])}")
    print(f"\nCareer Totals:")
    ct = data['career_totals']
    if ct:
        print(f"  Games: {ct.get('games', 'N/A')}")
        print(f"  Points: {ct.get('points', 'N/A')} ({ct.get('ppg', 'N/A')} PPG)")
        print(f"  Rebounds: {ct.get('rebounds', 'N/A')} ({ct.get('rpg', 'N/A')} RPG)")
        print(f"  Assists: {ct.get('assists', 'N/A')} ({ct.get('apg', 'N/A')} APG)")

    if data['awards']:
        print(f"\nAwards ({len(data['awards'])}):")
        for a in data['awards'][:10]:
            print(f"  {a['award']} - {a['year']}")
