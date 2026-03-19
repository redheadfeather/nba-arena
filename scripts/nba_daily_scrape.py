#!/usr/bin/env python3
"""
NBA Daily Scraper - 每日下午2点(北京时间)运行，汇总当天所有NBA比赛数据。
需要配合 Windows 任务计划程序 或其他调度器使用。

使用方法:
  python nba_daily_scrape.py                    # 爬取今天
  python nba_daily_scrape.py 20260317           # 爬取指定日期
"""
from playwright.sync_api import sync_playwright
import json
import sys
import os
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

# ====== 配置 ======
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')

# 球队缩写 → (中文名, 英文名)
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

# 球队中文名 → 缩写
TEAM_CN_TO_ABBR = {v[0]: k for k, v in TEAM_DISPLAY.items()}

# 球员名字翻译 - 从外部文件导入
import sys as _sys
_sys.path.insert(0, os.path.join(BASE_DIR, 'data'))
from player_names_cn import PLAYER_NAMES_CN

# 固定8场(北京时间中午12点场) - 可根据需要扩展
ALL_GAME_TEAMS = [
    ('CHO',), ('DEN',), ('MIL',), ('MIN',),
    ('NYK',), ('ORL',), ('SAC',), ('WAS',),
]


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


def is_dnp(mp):
    if not mp:
        return True
    return 'did not' in mp.lower() or 'dnp' in mp.lower()


def get_game_urls(date_str):
    """
    从赛程页面发现指定日期的实际比赛球队。
    date_str: YYYYMMDD
    """
    month = date_str[4:6]
    day = date_str[6:8]
    year = date_str[:4]

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()
        scoreboard_url = f"https://www.basketball-reference.com/boxscores/index.fcgi?month={month}&day={day}&year={year}"
        page.goto(scoreboard_url, timeout=30000)
        page.wait_for_load_state('domcontentloaded', timeout=20000)
        page.wait_for_timeout(1000)

        # Basketball Reference URLs use format: /boxscores/YYYYMMDD0TEAM.html (0 is separator)
        links = page.locator(f'a[href*="/boxscores/{date_str}0"]').all()
        game_urls = []
        seen = set()
        for l in links:
            href = l.get_attribute('href')
            # Verify it matches our date (avoiding partial matches)
            import re
            if href and re.search(r'/boxscores/' + date_str + r'0[A-Z]{3}\.html', href) and href not in seen:
                if '/pbp/' in href or '/shot-chart/' in href:
                    continue
                seen.add(href)
                if href.startswith('/'):
                    href = 'https://www.basketball-reference.com' + href
                game_urls.append(href)
        browser.close()

    print(f"  发现 {len(game_urls)} 场比赛")
    return game_urls


def scrape_game(page, url):
    page.goto(url, timeout=60000)
    page.wait_for_load_state('domcontentloaded', timeout=30000)
    page.wait_for_timeout(500)  # Reduced from 2000

    title = page.locator('h1').first.text_content()

    basic_tables = page.locator('table[id$="-game-basic"]').all()
    all_players = []

    for table in basic_tables:
        table_id = table.get_attribute('id') or ""
        team_abbr = table_id.replace('box-', '').replace('-game-basic', '')
        team_name = TEAM_DISPLAY.get(team_abbr, (team_abbr, team_abbr))[0]

        rows = table.locator('tbody tr').all()
        for row in rows:
            row_class = row.get_attribute('class') or ""
            if 'over_header' in row_class or 'thead' in row_class:
                continue

            name_cell = row.locator('th').first
            name_link = name_cell.locator('a')
            name = name_link.text_content() if name_link.count() > 0 else name_cell.text_content()

            if not name or name.strip() == '' or 'Player' in name:
                continue
            if 'team' in name.lower():
                continue

            cells = row.locator('td')
            cell_count = cells.count()

            # Basketball Reference: 0:MP,1:FG,2:FGA,3:FG%,4:3P,5:3PA,6:3P%,7:FT,8:FTA,9:FT%,
            # 10:ORB,11:DRB,12:TRB,13:AST,14:STL,15:BLK,16:TOV,17:PF,18:PTS,20:+/
            mp = cells.nth(0).text_content() if cell_count > 0 else ""
            pts = cells.nth(18).text_content() if cell_count > 18 else ""
            reb = cells.nth(12).text_content() if cell_count > 12 else ""
            ast = cells.nth(13).text_content() if cell_count > 13 else ""
            fg = cells.nth(1).text_content() + "/" + cells.nth(2).text_content() if cell_count > 2 else ""
            three_pt = cells.nth(4).text_content() + "/" + cells.nth(5).text_content() if cell_count > 5 else ""
            ft = cells.nth(7).text_content() + "/" + cells.nth(8).text_content() if cell_count > 8 else ""
            plus_minus = cells.nth(20).text_content() if cell_count > 20 else ""

            all_players.append({
                'name_en': name.strip(),
                'name_cn': translate_name(name.strip()),
                'team': team_name,
                'team_abbr': team_abbr,
                'mp': mp.strip(),
                'pts': pts.strip(),
                'reb': reb.strip(),
                'ast': ast.strip(),
                'fg': fg.strip(),
                '3pt': three_pt.strip(),
                'ft': ft.strip(),
                'plus_minus': plus_minus.strip()
            })

    return {'title': title, 'players': all_players}


def generate_md(all_games, date_str, date_cn):
    md = f"# NBA {date_cn} 比赛数据\n\n"

    for idx, g in enumerate(all_games):
        title = g.get('title', '')
        if not title:
            continue

        # 从 title 解析球队名，如 "Phoenix Suns at Milwaukee Bucks Box Score, March 10, 2026"
        # -> "Phoenix Suns" (客队) vs "Milwaukee Bucks" (主队)
        # TEAM_NAMES_CN: English team name -> Chinese name
        TEAM_NAMES_CN = {
            'Miami Heat': '热火', 'Charlotte Hornets': '黄蜂',
            'Oklahoma City Thunder': '雷霆', 'Orlando Magic': '魔术',
            'Detroit Pistons': '活塞', 'Washington Wizards': '奇才',
            'Indiana Pacers': '步行者', 'New York Knicks': '尼克斯',
            'Cleveland Cavaliers': '骑士', 'Milwaukee Bucks': '雄鹿',
            'Phoenix Suns': '太阳', 'Minnesota Timberwolves': '森林狼',
            'Philadelphia 76ers': '76人', 'Denver Nuggets': '掘金',
            'San Antonio Spurs': '马刺', 'Sacramento Kings': '国王',
            'Chicago Bulls': '公牛', 'Boston Celtics': '凯尔特人',
            'Golden State Warriors': '勇士', 'Los Angeles Lakers': '湖人',
            'Dallas Mavericks': '独行侠', 'Houston Rockets': '火箭',
            'Memphis Grizzlies': '灰熊', 'New Orleans Pelicans': '鹈鹕',
            'Utah Jazz': '爵士', 'Portland Trail Blazers': '开拓者',
            'Los Angeles Clippers': '快船', 'Atlanta Hawks': '老鹰',
            'Brooklyn Nets': '篮网', 'Toronto Raptors': '猛龙',
            'Charlotte Hornets': '黄蜂', 'Atlanta Hawks': '老鹰',
        }

        parts = title.split(' at ')
        if len(parts) != 2:
            t1_name, t2_name = '客队', '主队'
        else:
            away_en = parts[0].strip()
            home_en = parts[1].split(' Box Score')[0].strip()
            t1_name = TEAM_NAMES_CN.get(away_en, away_en)
            t2_name = TEAM_NAMES_CN.get(home_en, home_en)

        md += f"## 第{idx+1}场: {t1_name} vs {t2_name}\n\n"

        # 按客队/主队分组
        away_abbr = None
        home_abbr = None
        for p in g.get('players', []):
            if away_abbr is None:
                away_abbr = p['team_abbr']
            elif home_abbr is None and p['team_abbr'] != away_abbr:
                home_abbr = p['team_abbr']

        team1_players = [p for p in g.get('players', []) if p['team_abbr'] == away_abbr]
        team2_players = [p for p in g.get('players', []) if p['team_abbr'] == home_abbr]

        def sort_key(p):
            return 0 if not is_dnp(p['mp']) else 1

        team1_players.sort(key=sort_key)
        team2_players.sort(key=sort_key)

        for team_name, team_players in [(t1_name, team1_players), (t2_name, team2_players)]:
            md += f"### {team_name}\n\n"
            md += "| # | 球员 | 时间 | 得分 | 篮板 | 助攻 | 投篮 | 三分 | 罚球 | 正负 | 状态 |\n"
            md += "|---|------|------|------|------|------|------|------|------|------|------|\n"

            for i, p in enumerate(team_players, 1):
                mp = p['mp'] if p['mp'] and p['mp'] != '' else '-'
                pts = p['pts'] if p['pts'] and p['pts'] != '' else '-'
                reb = p['reb'] if p['reb'] and p['reb'] != '' else '-'
                ast = p['ast'] if p['ast'] and p['ast'] != '' else '-'
                fg = p['fg'] if p['fg'] and p['fg'] != '' else '-'
                three_pt = p['3pt'] if p['3pt'] and p['3pt'] != '' else '-'
                ft = p['ft'] if p['ft'] and p['ft'] != '' else '-'

                if is_dnp(p['mp']):
                    status = "未出场"
                    plus_minus = '-'
                else:
                    status = "出场"
                    plus_minus = p.get('plus_minus', '-')

                name_cn = translate_name(p['name_en'])
                md += f"| {i} | {name_cn} | {mp} | {pts} | {reb} | {ast} | {fg} | {three_pt} | {ft} | {plus_minus} | {status} |\n"

            md += "\n---\n\n"

    return md


def main():
    # 解析日期参数
    if len(sys.argv) >= 2:
        date_str = sys.argv[1]  # YYYYMMDD
    else:
        # 默认今天(北京时间)
        beijing_tz_offset = timedelta(hours=8)
        now_utc = datetime.utcnow()
        now_beijing = now_utc + beijing_tz_offset
        date_str = now_beijing.strftime('%Y%m%d')

    date_cn = f"{date_str[:4]}年{date_str[4:6]}月{date_str[6:]}日"
    print(f"开始爬取 {date_cn} 的NBA比赛数据...")

    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    game_urls = get_game_urls(date_str)
    all_games = []

    # Sequential scraping with reduced wait time
    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()

        for url in game_urls:
            short_name = url.split('/')[-1].replace('.html', '')
            print(f"  爬取 {short_name} ...", end='', flush=True)
            try:
                result = scrape_game(page, url)
                all_games.append(result)
                print(f" {len(result['players'])} players")
            except Exception as e:
                print(f" Error: {e}")
                all_games.append({'title': '', 'players': []})

        browser.close()

    # 保存JSON
    json_path = os.path.join(DATA_DIR, f"nba_{date_str}_complete.json")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(all_games, f, ensure_ascii=False, indent=2)
    print(f"数据已保存: {json_path}")

    # 生成Markdown
    md = generate_md(all_games, date_str, date_cn)
    md_path = os.path.join(OUTPUT_DIR, f"nba_{date_str}.md")
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md)
    print(f"Markdown已生成: {md_path}")


if __name__ == "__main__":
    main()
