"""
Scrape complete NBA player data with scrolling to load all players.
"""
from playwright.sync_api import sync_playwright
import json

# NBA player name translation map (English -> Chinese)
PLAYER_NAMES_CN = {
    # Heat vs Hornets
    "Kel'el Ware": "凯尔-尔-韦尔",
    "Norman Powell": "诺曼-鲍威尔",
    "Davion Mitchell": "达维恩-米切尔",
    "Tyler Herro": "泰勒-希罗",
    "Pelle Larsson": "佩勒-拉尔森",
    "Simone Fontecchio": "西蒙-丰特乔",
    "Myron Gardner": "迈伦-加德纳",
    "Keshad Johnson": "凯沙德-约翰逊",
    "Jaime Jaquez Jr.": "海梅-哈克斯 Jr.",
    "Vladislav Goldin": "弗拉迪斯拉夫-戈尔丁",
    "Dru Smith": "德鲁-史密斯",
    "Jahmir Young": "贾米尔-杨",
    "Kasparas Jakucionis": "卡斯帕拉斯-雅库西奥尼斯",
    "Nikola Jovic": "尼古拉-约维奇",
    "Bam Adebayo": "巴姆-阿德巴约",

    # Thunder vs Magic
    "Isaiah Hartenstein": "以赛亚-哈尔滕施泰因",
    "Chet Holmgren": "切特-霍姆格伦",
    "Shai Gilgeous-Alexander": "谢伊-吉尔杰斯-亚历山大",
    "Luguentz Dort": "吕冈特-多特",
    "Ajay Mitchell": "阿杰-米切尔",
    "Jaylin Williams": "杰林-威廉姆斯",
    "Alex Caruso": "亚历克斯-卡鲁索",
    "Isaiah Joe": "以赛亚-乔",
    "Aaron Wiggins": "阿龙-威金斯",
    "Cason Wallace": "卡森-华莱士",
    "Jared McCain": "贾雷德-麦克莱恩",
    "Payton Sandfort": "佩顿-桑德福特",
    "Kenrich Williams": "肯里奇-威廉姆斯",

    # Pistons vs Wizards
    "Tobias Harris": "托拜亚斯-哈里斯",
    "Duncan Robinson": "邓肯-罗宾逊",
    "Jalen Duren": "杰伦-杜伦",
    "Cade Cunningham": "卡德-坎宁安",
    "Ausar Thompson": "奥萨尔-汤普森",
    "Paul Reed": "保罗-里德",
    "Ronald Holland II": "罗纳德-霍兰德 II",
    "Javonte Green": "贾文特-格林",
    "Caris LeVert": "卡里斯-勒弗特",
    "Kevin Huerter": "凯文-赫尔特",
    "Marcus Sasser": "马库斯-萨瑟",
    "Daniss Jenkins": "丹尼斯-詹金斯",
    "Tolu Smith": "托卢-史密斯",

    # Pacers vs Knicks
    "Jarace Walker": "杰雷斯- walker",
    "Ivica Zubac": "伊维卡-祖巴茨",
    "T.J. McConnell": "T.J.-麦康奈尔",
    "Aaron Nesmith": "阿龙-内史密斯",
    "Kobe Brown": "科比-布朗",
    "Obi Toppin": "奥比-托平",
    "Jalen Slawson": "杰伦-斯劳森",
    "Jay Huff": "杰伊-哈夫",
    "Ben Sheppard": "本-谢泼德",
    "Quenton Jackson": "昆顿-杰克逊",
    "Kam Jones": "卡姆-琼斯",
    "Micah Potter": "迈卡-波特",

    # Cavaliers vs Bucks
    "Dean Wade": "迪恩-韦德",
    "Evan Mobley": "埃文- Mobley",
    "James Harden": "詹姆斯-哈登",
    "Donovan Mitchell": "多诺万-米切尔",
    "Sam Merrill": "萨姆-梅里尔",
    "Thomas Bryant": "托马斯-布莱恩特",
    "Dennis Schroder": "丹尼斯-施罗德",
    "Max Strus": "马克斯-斯特鲁斯",
    "Jaylon Tyson": "杰隆-泰森",
    "Keon Ellis": "基恩-埃利斯",
    "Larry Nance Jr.": "拉里-南斯 Jr.",
    "Tristan Enaruna": "特里斯坦-恩纳鲁纳",
    "Nae'Qwan Tomlin": "纳奎恩-汤姆林",
    "Riley Minix": "莱利-米尼克斯",

    # Suns vs Timberwolves
    "Royce O'Neale": "罗伊斯-奥尼尔",
    "Oso Ighodaro": "奥索-伊戈达罗",
    "Devin Booker": "德文-布克",
    "Collin Gillespie": "科林-吉莱斯皮",
    "Jalen Green": "杰伦-格林",
    "Isaiah Livers": "以赛亚-利弗斯",
    "Haywood Highsmith": "海伍德-海史密斯",
    "Ryan Dunn": "瑞安-邓恩",
    "Rasheer Fleming": "拉希尔-弗莱明",
    "Khaman Maluach": "卡曼-马卢阿奇",
    "Jordan Goodwin": "乔丹-古德温",
    "Jamaree Bouyea": "贾马雷-布耶亚",
    "Amir Coffey": "阿米尔-科菲",

    # 76ers vs Nuggets
    "Justin Edwards": "贾斯汀-爱德华兹",
    "Dominick Barlow": "多米尼克-巴洛",
    "Adem Bona": "阿德姆-博纳",
    "Quentin Grimes": "昆廷-格里姆斯",
    "VJ Edgecombe": "V.J.-埃奇科姆",
    "Trendon Watford": "特伦登-沃特福德",
    "MarJon Beauchamp": "马乔恩-博尚",
    "Dalen Terry": "达伦-特里",
    "Andre Drummond": "安德烈-德拉蒙德",
    "Cameron Payne": "卡梅隆-佩恩",
    "Kyle Lowry": "凯尔-洛瑞",

    # Spurs vs Kings
    "Harrison Barnes": "哈里森-巴恩斯",
    "Julian Champagnie": "朱利安-尚帕尼",
    "Victor Wembanyama": "维克托-温班亚玛",
    "De'Aaron Fox": "德阿龙-福克斯",
    "Stephon Castle": "斯蒂芬-卡斯尔",
    "Kelly Olynyk": "凯利-奥利尼克",
    "Lindy Waters III": "林迪-沃特斯 III",
    "Keldon Johnson": "凯尔登-约翰逊",
    "Carter Bryant": "卡特-布莱恩特",
    "Bismack Biyombo": "俾斯麦-比永博",
    "Luke Kornet": "卢克-科尔内特",
    "Jordan McLaughlin": "乔丹-麦克劳克林",
    "Dylan Harper": "迪伦-哈珀",
    "Mason Plumlee": "梅森-普拉姆利",
}

def translate_name(name):
    """Translate English name to Chinese."""
    # Try exact match first
    if name in PLAYER_NAMES_CN:
        return PLAYER_NAMES_CN[name]

    # Try partial match (player might be stored with different formatting)
    for eng, cn in PLAYER_NAMES_CN.items():
        # Remove Jr., Sr., etc for comparison
        eng_base = eng.replace(' Jr.', '').replace(' Sr.', '').replace(' III', '').replace(' II', '')
        name_base = name.replace(' Jr.', '').replace(' Sr.', '').replace(' III', '').replace(' II', '')
        if eng_base in name_base or name_base in eng_base:
            return cn

    # If no translation found, return original
    return name

def scrape_game_with_scroll(page, game_id):
    """Scrape a game with scrolling to load all players."""
    url = f"https://www.espn.com/nba/boxscore/_/gameId/{game_id}"
    page.goto(url, timeout=60000)
    page.wait_for_load_state('domcontentloaded')
    page.wait_for_timeout(3000)

    # Scroll down multiple times to trigger lazy loading
    for _ in range(5):
        page.evaluate("window.scrollBy(0, 500)")
        page.wait_for_timeout(500)

    # Get team names and scores
    teams = {}
    team_rows = page.locator('.Scoreboard .TeamPairingMatchup .TeamPairingTeam').all()
    for row in team_rows[:2]:
        try:
            team_name = row.locator('.TeamPairingTeamName').text_content()
            score = row.locator('.ScoreboardScoreCell').text_content()
            teams[team_name] = score
        except:
            pass

    # Get ALL player rows - need to look for more specific selectors
    all_players = []

    # Method 1: Find all rows with player info in the boxscore table
    # ESPN uses different structures, let's try multiple approaches

    # Look for athlete rows
    athlete_rows = page.locator('[data-idx]').all()

    # Look for stat table rows
    stat_table_rows = page.locator('.BoxscoreTable tr').all()

    # Look for player name links
    player_links = page.locator('.BoxscorePlayerName a, .PlayerName a, a[href*="/player/_/id/"]').all()

    # Get the raw HTML content for parsing
    html = page.content()

    # Parse player data from the page's JavaScript data
    # ESPN embeds data in __PRELOADED_STATE__ or similar
    import re
    state_match = re.search(r'window\.__PRELOADED_STATE__\s*=\s*({.*?});', html, re.DOTALL)
    if state_match:
        try:
            import json
            state = json.loads(state_match.group(1))
            # Try to extract player data from state
        except:
            pass

    # For now, extract what we can from the table
    # The table structure is: header, then player rows with stats

    # Find the boxscore tables
    tables = page.locator('.BoxscoreTable').all()

    current_team = "Home"
    for table in tables:
        try:
            # Check for team name in table header
            team_header = table.locator('thead th').first.text_content()
            if 'MIA' in team_header or 'Heat' in team_header:
                current_team = "Heat"
            elif 'CHA' in team_header or 'Hornets' in team_header:
                current_team = "Hornets"
            elif 'OKC' in team_header or 'Thunder' in team_header:
                current_team = "Thunder"
            elif 'ORL' in team_header or 'Magic' in team_header:
                current_team = "Magic"
            # ... more teams
        except:
            pass

        # Get rows
        rows = table.locator('tbody tr').all()
        for row in rows:
            cells = row.locator('td').all_text_contents()
            if cells and len(cells) > 1:
                # Check if first cell is a player name
                first_cell = cells[0].strip()
                if first_cell and not first_cell.isdigit() and 'team' not in first_cell.lower():
                    all_players.append({
                        'team': current_team,
                        'name': first_cell,
                        'stats': cells
                    })

    return {
        'game_id': game_id,
        'teams': teams,
        'players': all_players
    }

def main():
    game_ids = [
        '401810846', '401810847', '401810848', '401810849',
        '401810850', '401810851', '401810852', '401810853'
    ]

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()

        all_data = {'games': []}

        for game_id in game_ids:
            print(f"Scraping game {game_id}...")
            result = scrape_game_with_scroll(page, game_id)
            all_data['games'].append(result)

            # Print sample with Chinese names
            print(f"  Teams: {result['teams']}")
            print(f"  Players found: {len(result['players'])}")
            for p_data in result['players'][:3]:
                cn_name = translate_name(p_data['name'])
                print(f"    - {cn_name} ({p_data['name']})")

        browser.close()

    # Save JSON
    with open('nba_full_data.json', 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    print(f"\nSaved to nba_full_data.json")

if __name__ == "__main__":
    main()
