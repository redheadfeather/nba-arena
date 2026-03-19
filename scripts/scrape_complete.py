"""
Scrape complete NBA player data from Basketball Reference - all players including DNP.
"""
from playwright.sync_api import sync_playwright
import json

GAME_URLS = [
    "https://www.basketball-reference.com/boxscores/202603170CHO.html",  # Heat vs Hornets
    "https://www.basketball-reference.com/boxscores/202603170DEN.html",  # Thunder vs Nuggets
    "https://www.basketball-reference.com/boxscores/202603170MIL.html",  # Cavaliers vs Bucks
    "https://www.basketball-reference.com/boxscores/202603170MIN.html",  # Suns vs Timberwolves
    "https://www.basketball-reference.com/boxscores/202603170NYK.html",  # Pacers vs Knicks
    "https://www.basketball-reference.com/boxscores/202603170ORL.html",  # Thunder vs Magic
    "https://www.basketball-reference.com/boxscores/202603170SAC.html",  # Spurs vs Kings
    "https://www.basketball-reference.com/boxscores/202603170WAS.html",  # Pistons vs Wizards
]

# Team abbreviation to Chinese name
TEAM_NAMES = {
    'MIA': '热火', 'CHO': '黄蜂', 'OKC': '雷霆', 'ORL': '魔术',
    'DET': '活塞', 'WAS': '奇才', 'IND': '步行者', 'NYK': '尼克斯',
    'CLE': '骑士', 'MIL': '雄鹿', 'PHO': '太阳', 'MIN': '森林狼',
    'PHI': '76人', 'DEN': '掘金', 'SAS': '马刺', 'SAC': '国王',
    'CHI': '公牛', 'BOS': '凯尔特人', 'GSW': '勇士', 'LAL': '湖人',
    'DAL': '独行侠', 'HOU': '火箭', 'MEM': '灰熊', 'NOP': '鹈鹕',
    'UTA': '爵士', 'POR': '开拓者', 'LAC': '快船', 'ATL': '老鹰',
    'CHA': '黄蜂', 'BRK': '篮网', 'TOR': '猛龙', 'ORL': '魔术',
}

# Player name translation
PLAYER_NAMES_CN = {
    "Tyler Herro": "泰勒-希罗", "Norman Powell": "诺曼-鲍威尔",
    "Kel'el Ware": "凯尔-韦尔", "Pelle Larsson": "佩勒-拉尔森",
    "Davion Mitchell": "达维恩-米切尔", "Bam Adebayo": "巴姆-阿德巴约",
    "Nikola Jovic": "尼古拉-约维奇", "Jaime Jaquez Jr.": "海梅-哈克斯",
    "Keshad Johnson": "凯沙德-约翰逊", "Dru Smith": "德鲁-史密斯",
    "Vladislav Goldin": "弗拉迪斯拉夫-戈尔丁", "Jahmir Young": "贾米尔-杨",
    "Myron Gardner": "迈伦-加德纳", "Kasparas Jakucionis": "卡斯帕拉斯-雅库西奥尼斯",

    "Chet Holmgren": "切特-霍姆格伦", "Shai Gilgeous-Alexander": "谢伊-吉尔杰斯-亚历山大",
    "Luguentz Dort": "卢根特-多特", "Isaiah Hartenstein": "以赛亚-哈尔滕施泰因",
    "Alex Caruso": "亚历克斯-卡鲁索", "Jaylin Williams": "杰林-威廉姆斯",
    "Isaiah Joe": "以赛亚-乔", "Cason Wallace": "卡森-华莱士",
    "Jared McCain": "贾雷德-麦克莱恩", "Ajay Mitchell": "阿杰-米切尔",
    "Aaron Wiggins": "阿龙-威金斯", "Kenrich Williams": "肯里奇-威廉姆斯",
    "Lindy Waters III": "林迪-沃特斯", "Nick Wagner": "尼克-瓦格纳",
    "Khelcey Murray": "克尔切-穆雷", "Kylan Boswell": "凯兰-鲍斯威尔",

    "Paolo Banchero": "保罗-班凯罗", "Franz Wagner": "弗朗茨-瓦格纳",
    "Jalen Suggs": "杰伦-萨格斯", "Cole Anthony": "科尔-安东尼",
    "Moritz Wagner": "莫里茨-瓦格纳", "Joe Ingles": "乔-英格尔斯",
    "Gary Harris": "加里-哈里斯", "Jonathan Isaac": "乔纳森-艾萨克",
    "Wendell Carter Jr.": "温德尔-卡特", "Patrick Beverley": "帕特里克-贝弗利",
    "Jett Howard": "杰特-霍华德", "Kevon Looney": "凯文-鲁尼",
    "Caleb Houstan": "卡莱布-休斯顿", "Admiral Schofield": "阿德米拉尔-斯科菲尔德",

    "Tobias Harris": "托拜亚斯-哈里斯", "Cade Cunningham": "卡德-坎宁安",
    "Jalen Duren": "杰伦-杜伦", "Ausar Thompson": "奥萨尔-汤普森",
    "Paul Reed": "保罗-里德", "Marcus Sasser": "马库斯-萨瑟",
    "Kevin Huerter": "凯文-赫尔特", "Caris LeVert": "卡里斯-勒弗特",
    "Ron Holland II": "小罗恩-霍兰德", "Javonte Green": "贾文特-格林",
    "Duncan Robinson": "邓肯-罗宾逊", "Daniss Jenkins": "丹尼斯-詹金斯",
    "Tolu Smith": "托卢-史密斯", "Jaden McDaniels": "杰登-麦克丹尼尔斯",
    "Bruce Brown": "布鲁斯-布朗", "Simone Fontecchio": "西蒙-丰特乔",

    "Jordan Poole": "乔丹-普尔", "Kyle Kuzma": "凯尔-库兹马",
    "Bilal Coulibaly": "比拉尔-库利巴利", "Alexandre Sarr": "亚历山大-萨尔",
    "Jonas Valanciunas": "乔纳斯-瓦兰丘纳斯", "Corey Kispert": "科里-基斯珀特",
    "Deni Avdija": "丹尼-阿夫迪贾", "Malik Monk": "马利克-蒙克",
    "Mike Sanderson": "迈克-桑德森", "Bennedict Mathurin": "贝内迪克特-马图林",
    "Andrew Nembhard": "安德鲁-内姆哈德", "Quenton Jackson": "昆顿-杰克逊",

    "Tyrese Haliburton": "泰雷斯-哈利伯顿", "Pascal Siakam": "帕斯卡尔-西亚卡姆",
    "Myles Turner": "迈尔斯-特纳", "Obi Toppin": "奥比-托平",
    "T.J. McConnell": "T.J.-麦康奈尔", "Aaron Nesmith": "阿龙-内史密斯",
    "Jarace Walker": "杰雷斯-沃克", "Ivica Zubac": "伊维卡-祖巴茨",
    "Kobe Brown": "科比-布朗", "Jalen Smith": "杰伦-史密斯",
    "Isaac Brown": "艾萨克-布朗", "Ben Sheppard": "本-谢泼德",

    "OG Anunoby": "OG-阿努诺比", "Jalen Brunson": "杰伦-布伦森",
    "Mikal Bridges": "米卡尔-布里奇斯", "Josh Hart": "乔什-哈特",
    "Karl-Anthony Towns": "卡尔-安东尼-唐斯", "Donte DiVincenzo": "唐特-迪温琴佐",
    "Anfernee Simons": "安芬尼-西蒙斯", "Julius Randle": "朱利叶斯-兰德尔",
    "Miles McBride": "迈尔斯-麦克布赖德", " Precious Achiuwa": "普雷舍斯-阿丘瓦",
    "Jacob Topp": "雅各布-托普", "P.J. Washington": "P.J.-华盛顿",

    "Dean Wade": "迪恩-韦德", "Evan Mobley": "埃文-莫布利",
    "James Harden": "詹姆斯-哈登", "Donovan Mitchell": "多诺万-米切尔",
    "Sam Merrill": "萨姆-梅里尔", "Isaac Okoro": "艾萨克-奥科罗",
    "Darius Garland": "达里厄斯-加兰", "Jarrett Allen": "贾勒特-艾伦",
    "Ty Jerome": "泰-杰罗姆", "Tristan Thompson": "特里斯坦-汤普森",
    "Max Strus": "马克斯-斯特鲁斯", "Caris LeVert": "卡里斯-勒弗特",
    "Dennis Schroder": "丹尼斯-施罗德", "Jaylon Tyson": "杰隆-泰森",
    "Keon Ellis": "基恩-埃利斯", "Thomas Bryant": "托马斯-布莱恩特",

    "Giannis Antetokounmpo": "扬尼斯-阿德托昆博",
    "Damian Lillard": "达米安-利拉德", "Khris Middleton": "克里斯-米德尔顿",
    "Brook Lopez": "布鲁克-洛佩兹", "Bobby Portis": "鲍比-波蒂斯",
    "Patrick Beverley": "帕特里克-贝弗利", "Malik Allen": "马利克-艾伦",
    "Kyle Kuzma": "凯尔-库兹马", "Julius Randle": "朱利叶斯-兰德尔",
    "Donte DiVincenzo": "唐特-迪温琴佐", "A.J. Johnson": "A.J.约翰逊",
    "Danilo Gallinari": "达尼罗-加里纳利", "Jerome Allen": "杰罗姆-艾伦",

    "Kevin Durant": "凯文-杜兰特", "Devin Booker": "德文-布克",
    "Bradley Beal": "布拉德利-比尔", "Jusuf Nurkic": "尤素夫-努尔基奇",
    "Royce O'Neale": "罗伊斯-奥尼尔", "Grayson Allen": "格雷森-艾伦",
    "Oso Ighodaro": "奥索-伊戈达罗", "Nassir Little": "纳西尔-利特尔",
    "Bol Bol": "博尔-博尔", "Collin Gillespie": "科林-吉莱斯皮",
    "Jalen Green": "杰伦-格林", "Tyrese Haliburton": "泰雷斯-哈利伯顿",
    "Justice Jones": "贾斯蒂斯-琼斯", "Malik Wesley": "马利克-韦斯利",

    "Anthony Edwards": "安东尼-爱德华兹", "Karl-Anthony Towns": "卡尔-安东尼-唐斯",
    "Rudy Gobert": "鲁迪-戈贝尔", "Mike Conley": "迈克-康利",
    "Jaden McDaniels": "杰登-麦克丹尼尔斯", "Naz Reid": "纳兹-里德",
    "Nickeil Alexander-Walker": "尼基尔-亚历山大-沃克",
    "Kyle Anderson": "凯尔-安德森", "Donovan Mitchell": "多诺万-米切尔",
    "Julius Randle": "朱利叶斯-兰德尔", "Jordan McLaughlin": "乔丹-麦克劳克林",
    "Dylan McIlrath": "迪伦-麦克拉特", "Jaylen Clark": "杰林-克拉克",

    "Joel Embiid": "乔尔-恩比德", "Tyrese Maxey": "泰雷斯-马克西",
    "Paul George": "保罗-乔治", "Nicolas Batum": "尼古拉斯-巴图姆",
    "Kyle Lowry": "凯尔-洛瑞", "Reggie Jackson": "雷吉-杰克逊",
    "Marcus Morris": "马库斯-莫里斯", "KJ Martin": "K.J.马丁",
    "Justin Edwards": "贾斯汀-爱德华兹", "Jabari Parker": "贾巴里-帕克",
    "Adem Bona": "阿德姆-博纳", "Quentin Grimes": "昆廷-格里姆斯",
    "VJ Edgecombe": "V.J.埃奇科姆", "Jeffrey Carlin": "杰弗里-卡林",

    "Nikola Jokic": "尼古拉-约基奇", "Jamal Murray": "贾马尔-穆雷",
    "Michael Porter Jr.": "小迈克尔-波特", "Aaron Gordon": "阿龙-戈登",
    "Kentavious Caldwell-Pope": "肯塔维厄斯-考德威尔-波普",
    "Russell Westbrook": "拉塞尔-威斯布鲁克", "DeAndre Jordan": "德安德烈-乔丹",
    "Christian Braun": "克里斯蒂安-布劳恩", "Peyton Watson": "佩顿-沃特森",
    "Davon Reed": "达文-里德", "Hunter Tyson": "亨特-泰森",
    "Collin Gillespie": "科林-吉莱斯皮", "Zeke Nnaji": "泽克-纳吉",

    "Harrison Barnes": "哈里森-巴恩斯", "Victor Wembanyama": "维克托-温班亚玛",
    "De'Aaron Fox": "德阿龙-福克斯", "Stephon Castle": "斯蒂芬-卡斯尔",
    "Chris Paul": "克里斯-保罗", "Devin Vassell": "德文-瓦塞尔",
    "Keldon Johnson": "凯尔登-约翰逊", "Jeremy Sochan": "杰里米-索坎",
    "Zach Collins": "扎克-柯林斯", "Julian Champagnie": "朱利安-尚帕尼",
    "Blake Wesley": "布莱克-韦斯利", "Seth": "塞斯",
    "Mason Plumlee": "梅森-普拉姆利", "Dylan Harper": "迪伦-哈珀",
    "Lindy Waters III": "林迪-沃特斯", "Jamal Shead": "贾马尔-谢德",

    "De'Aaron Fox": "德阿龙-福克斯", "Domantas Sabonis": "多曼塔斯-萨博尼斯",
    "Keegan Murray": "基根-穆雷", "Kevin Huerter": "凯文-赫尔特",
    "Malik Monk": "马利克-蒙克", "Trey Lyles": "特雷-莱尔斯",
    "Keon Ellis": "基恩-埃利斯", "Kris Dunn": "克里斯-邓恩",
    "Carter Bryant": "卡特-布莱恩特", "Markieff Morris": "马基夫-莫里斯",
    "Luke Kornet": "卢克-科尔内特", "Anton Watson": "安东-沃特森",
    "Boogie Ellis": "布吉-埃利斯", "Brad Newley": "布拉德-纽利",
}

def translate_name(name):
    if not name:
        return name
    name = name.strip()
    if name in PLAYER_NAMES_CN:
        return PLAYER_NAMES_CN[name]
    # Try partial match
    for eng, cn in PLAYER_NAMES_CN.items():
        eng_clean = eng.replace(' Jr.', '').replace(' Sr.', '').replace(' III', '').replace(' II', '').replace(' IV', '')
        name_clean = name.replace(' Jr.', '').replace(' Sr.', '').replace(' III', '').replace(' II', '').replace(' IV', '')
        if eng_clean in name_clean or name_clean in eng_clean:
            return cn
    return name

def scrape_game(page, url):
    """Scrape a single game."""
    page.goto(url, timeout=60000)
    page.wait_for_load_state('domcontentloaded', timeout=30000)
    page.wait_for_timeout(3000)

    # Get title
    title = page.locator('h1').first.text_content()
    print(f"  Title: {title}")

    # Find teams
    teams = []
    team_links = page.locator('.boxscore a[href*="/teams/"]').all()
    for t in team_links[:2]:
        teams.append(t.text_content())

    # Get basic boxscore tables only (not quarterly)
    basic_tables = page.locator('table[id$="-game-basic"]').all()
    print(f"  Basic tables: {len(basic_tables)}")

    all_players = []

    for table in basic_tables:
        table_id = table.get_attribute('id') or ""
        # e.g., "box-MIA-game-basic" -> "MIA"
        team_abbr = table_id.replace('box-', '').replace('-game-basic', '')
        team_name = TEAM_NAMES.get(team_abbr, team_abbr)

        # Get player rows
        rows = table.locator('tbody tr').all()

        for row in rows:
            # Skip header rows
            row_class = row.get_attribute('class') or ""
            if 'over_header' in row_class or 'thead' in row_class:
                continue

            # Get player name
            name_cell = row.locator('th').first
            name_link = name_cell.locator('a')
            if name_link.count() > 0:
                name = name_link.text_content()
            else:
                name = name_cell.text_content()

            if not name or name.strip() == '' or 'Player' in name:
                continue

            # Skip team totals
            if 'team' in name.lower():
                continue

            # Get stats
            cells = row.locator('td')
            cell_count = cells.count()

            # Basketball Reference column order (21 columns after name):
            # 0:MP, 1:FG, 2:FGA, 3:FG%, 4:3P, 5:3PA, 6:3P%, 7:FT, 8:FTA, 9:FT%, 10:ORB, 11:DRB, 12:TRB, 13:AST, 14:STL, 15:BLK, 16:TOV, 17:PF, 18:PTS, 20:+/- (19 is on/off impact)
            mp = cells.nth(0).text_content() if cell_count > 0 else ""
            pts = cells.nth(18).text_content() if cell_count > 18 else ""
            reb = cells.nth(12).text_content() if cell_count > 12 else ""
            ast = cells.nth(13).text_content() if cell_count > 13 else ""
            fg = cells.nth(1).text_content() + "/" + cells.nth(2).text_content() if cell_count > 2 else ""
            three_pt = cells.nth(4).text_content() + "/" + cells.nth(5).text_content() if cell_count > 5 else ""
            ft = cells.nth(7).text_content() + "/" + cells.nth(8).text_content() if cell_count > 8 else ""
            plus_minus = cells.nth(20).text_content() if cell_count > 20 else ""

            # Check if played
            played = mp not in ['', '0', 'DNP', '0:00']

            all_players.append({
                'team_abbr': team_abbr,
                'team': team_name,
                'name_en': name.strip(),
                'name_cn': translate_name(name),
                'played': played,
                'mp': mp,
                'pts': pts,
                'reb': reb,
                'ast': ast,
                'fg': fg,
                '3pt': three_pt,
                'ft': ft,
                'plus_minus': plus_minus
            })

    return {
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
            print(f"\nProcessing: {url.split('/')[-1]}")
            try:
                result = scrape_game(page, url)
                all_games.append(result)
                print(f"  Found {len(result['players'])} players")
            except Exception as e:
                print(f"  Error: {e}")
                import traceback
                traceback.print_exc()

        browser.close()

    # Save
    with open('data/nba_complete.json', 'w', encoding='utf-8') as f:
        json.dump(all_games, f, ensure_ascii=False, indent=2)

    print(f"\n\nSaved {len(all_games)} games to data/nba_complete.json")

    # Generate markdown
    md = "# NBA 2026年3月17日 比赛数据\n\n"

    game_match = {
        'Heat at Charlotte Hornets': ('热火', '黄蜂', '106', '136'),
        'Oklahoma City Thunder at Denver Nuggets': ('雷霆', '掘金', '113', '124'),
        'Cleveland Cavaliers at Milwaukee Bucks': ('骑士', '雄鹿', '123', '116'),
        'Phoenix Suns at Minnesota Timberwolves': ('太阳', '森林狼', '104', '116'),
        'Indiana Pacers at New York Knicks': ('步行者', '尼克斯', '110', '136'),
        'Oklahoma City Thunder at Orlando Magic': ('雷霆', '魔术', '113', '108'),
        'San Antonio Spurs at Sacramento Kings': ('马刺', '国王', '132', '104'),
        'Detroit Pistons at Washington Wizards': ('活塞', '奇才', '130', '117'),
    }

    for idx, g in enumerate(all_games):
        title = g.get('title', '')
        t1, t2, s1, s2 = game_match.get(title, ('主队', '客队', '?', '?'))

        md += f"## 第{idx+1}场: {t1} vs {t2}\n"
        md += f"**比分: {s1} - {s2}**\n\n"

        # Split players by team
        team1_players = []
        team2_players = []
        for p in g.get('players', []):
            if p['team'] == t1:
                team1_players.append(p)
            else:
                team2_players.append(p)

        # Team 1
        md += f"### {t1}\n\n"
        md += "| 球员 | 时间 | 得分 | 篮板 | 助攻 | 投篮 | 三分 | 罚球 | 状态 |\n"
        md += "|------|------|------|------|------|------|------|------|------|\n"
        for p in team1_players:
            status = "✓" if p['played'] else "DNP"
            md += f"| {p['name_cn']} | {p['mp']} | {p['pts']} | {p['reb']} | {p['ast']} | {p['fg']} | {p['3pt']} | {p['ft']} | {status} |\n"

        # Team 2
        md += f"\n### {t2}\n\n"
        md += "| 球员 | 时间 | 得分 | 篮板 | 助攻 | 投篮 | 三分 | 罚球 | 状态 |\n"
        md += "|------|------|------|------|------|------|------|------|------|\n"
        for p in team2_players:
            status = "✓" if p['played'] else "DNP"
            md += f"| {p['name_cn']} | {p['mp']} | {p['pts']} | {p['reb']} | {p['ast']} | {p['fg']} | {p['3pt']} | {p['ft']} | {status} |\n"

        md += "\n---\n\n"

    with open('data/nba_20260317_full.md', 'w', encoding='utf-8') as f:
        f.write(md)

    print("Generated data/nba_20260317_full.md")
    print("\nSample:")
    print(md[:2000])

if __name__ == "__main__":
    main()
