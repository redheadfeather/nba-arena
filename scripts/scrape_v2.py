"""
Scrape NBA player data with Chinese names.
Uses the working approach from extract_boxscore.py
"""
from playwright.sync_api import sync_playwright
import json

# NBA player name translation map
PLAYER_NAMES_CN = {
    # Heat
    "Kel'el Ware": "凯尔-韦尔", "Norman Powell": "诺曼-鲍威尔",
    "Davion Mitchell": "达维恩-米切尔", "Tyler Herro": "泰勒-希罗",
    "Pelle Larsson": "佩勒-拉尔森", "Simone Fontecchio": "西蒙-丰特乔",
    "Myron Gardner": "迈伦-加德纳", "Keshad Johnson": "凯沙德-约翰逊",
    "Jaime Jaquez Jr.": "海梅-哈克斯", "Vladislav Goldin": "弗拉迪斯拉夫-戈尔丁",
    "Dru Smith": "德鲁-史密斯", "Jahmir Young": "贾米尔-杨",
    "Kasparas Jakucionis": "卡斯帕拉斯-雅库西奥尼斯", "Nikola Jovic": "尼古拉-约维奇",
    "Bam Adebayo": "巴姆-阿德巴约",

    # Hornets
    "Miles Bridges": "迈尔斯-布里奇斯", "LaMelo Ball": "拉梅洛-鲍尔",
    "Brandon Miller": "布兰登-米勒", "Mark Williams": "马克-威廉姆斯",
    "Gordon Hayward": "戈登-海沃德", "P.J. Washington": "P.J.-华盛顿",
    "Cody Martin": "科迪-马丁", "Jalen Smith": "杰伦-史密斯",
    "Vasilije Micic": "瓦西里耶-米西奇", "Nick Smith Jr.": "小尼克-史密斯",

    # Thunder
    "Isaiah Hartenstein": "以赛亚-哈尔滕施泰因", "Chet Holmgren": "切特-霍姆格伦",
    "Shai Gilgeous-Alexander": "谢伊-吉尔杰斯-亚历山大",
    "Luguentz Dort": "卢根特-多特", "Ajay Mitchell": "阿杰-米切尔",
    "Jaylin Williams": "杰林-威廉姆斯", "Alex Caruso": "亚历克斯-卡鲁索",
    "Isaiah Joe": "以赛亚-乔", "Aaron Wiggins": "阿龙-威金斯",
    "Cason Wallace": "卡森-华莱士", "Jared McCain": "贾雷德-麦克莱恩",
    "Payton Sandfort": "佩顿-桑德福特", "Kenrich Williams": "肯里奇-威廉姆斯",
    "Lindy Waters III": "林迪-沃特斯", "J. Williams": "威廉姆斯",

    # Magic
    "Paolo Banchero": "保罗-班凯罗", "Franz Wagner": "弗朗茨-瓦格纳",
    "Jalen Suggs": "杰伦-萨格斯", "Wendell Carter Jr.": "温德尔-卡特",
    "Cole Anthony": "科尔-安东尼", "Patrick Suggs": "帕特里克-萨格斯",
    "Joe Ingles": "乔-英格尔斯", "Gary Harris": "加里-哈里斯",
    "Jonathan Isaac": "乔纳森-艾萨克", "Moritz Wagner": "莫里茨-瓦格纳",
    "Jett Howard": "杰特-霍华德", "Kevon Looney": "凯文-鲁尼",

    # Pistons
    "Tobias Harris": "托拜亚斯-哈里斯", "Duncan Robinson": "邓肯-罗宾逊",
    "Jalen Duren": "杰伦-杜伦", "Cade Cunningham": "卡德-坎宁安",
    "Ausar Thompson": "奥萨尔-汤普森", "Paul Reed": "保罗-里德",
    "Ronald Holland II": "小罗纳德-霍兰德", "Javonte Green": "贾文特-格林",
    "Caris LeVert": "卡里斯-勒弗特", "Kevin Huerter": "凯文-赫尔特",
    "Marcus Sasser": "马库斯-萨瑟", "Daniss Jenkins": "丹尼斯-詹金斯",
    "Tolu Smith": "托卢-史密斯", "Jaden McDaniels": "杰登-麦克丹尼尔斯",

    # Wizards
    "Jordan Poole": "乔丹-普尔", "Kyle Kuzma": "凯尔-库兹马",
    "Bilal Coulibaly": "比拉尔-库利巴利", "Alexandre Sarr": "亚历山大-萨尔",
    "Valanciunas": "瓦兰丘纳斯", "Jonas Valanciunas": "乔纳斯-瓦兰丘纳斯",
    "Corey Kispert": "科里-基斯珀特", "Deni Avdija": "丹尼-阿夫迪贾",
    "Malik Monk": "马利克-蒙克", "Mike Sanderson": "迈克-桑德森",

    # Pacers
    "Tyrese Haliburton": "泰雷斯-哈利伯顿", "Pascal Siakam": "帕斯卡尔-西亚卡姆",
    "Myles Turner": "迈尔斯-特纳", "Bennedict Mathurin": "贝内迪克特-马图林",
    "Andrew Nembhard": "安德鲁-内姆哈德", "Obi Toppin": "奥比-托平",
    "Jalen Smith": "杰伦-史密斯", "Aaron Nesmith": "阿龙-内史密斯",
    "Kobe Brown": "科比-布朗", "T.J. McConnell": "T.J.-麦康奈尔",
    "Isaac Brown": "艾萨克-布朗", "Jarace Walker": "杰雷斯-沃克",
    "Ivica Zubac": "伊维卡-祖巴茨", "Quenton Jackson": "昆顿-杰克逊",
    "J. McConnell": "麦康奈尔",

    # Knicks
    "OG Anunoby": "OG-阿努诺比", "Jalen Brunson": "杰伦-布伦森",
    "Donte DiVincenzo": "唐特-迪温琴佐", "Julius Randle": "朱利叶斯-兰德尔",
    "Mikal Bridges": "米卡尔-布里奇斯", "Josh Hart": "乔什-哈特",
    "Anfernee Simons": "安芬尼-西蒙斯", "Karl-Anthony Towns": "卡尔-安东尼-唐斯",
    "J. Slawson": "J. 斯劳森", "Jay Huff": "杰伊-哈夫",
    "Ben Sheppard": "本-谢泼德", "Cam Whitmore": "卡姆-惠特莫尔",
    " Precious Achiuwa": "普雷舍斯-阿丘瓦", "M. McBride": "麦克布赖德",

    # Cavaliers
    "Dean Wade": "迪恩-韦德", "Evan Mobley": "埃文-莫布利",
    "James Harden": "詹姆斯-哈登", "Donovan Mitchell": "多诺万-米切尔",
    "Sam Merrill": "萨姆-梅里尔", "Isaac Okoro": "艾萨克-奥科罗",
    "Darius Garland": "达里厄斯-加兰", "Jarrett Allen": "贾勒特-艾伦",
    "Max Strus": "马克斯-斯特鲁斯", "Ty Jerome": "泰-杰罗姆",
    "Caris LeVert": "卡里斯-勒弗特", "Tristan Thompson": "特里斯坦-汤普森",
    "Dennis Schroder": "丹尼斯-施罗德", "Jaylon Tyson": "杰隆-泰森",
    "Keon Ellis": "基恩-埃利斯", "Thomas Bryant": "托马斯-布莱恩特",

    # Bucks
    "Giannis Antetokounmpo": "扬尼斯-阿德托昆博",
    "Damian Lillard": "达米安-利拉德", "Khris Middleton": "克里斯-米德尔顿",
    "Brook Lopez": "布鲁克-洛佩兹", "Bobby Portis": "鲍比-波蒂斯",
    "Patrick Beverley": "帕特里克-贝弗利", "Malik Allen": "马利克-艾伦",
    "A.J. Johnson": "A.J. 约翰逊", "Danilo Gallinari": "达尼罗-加里纳利",

    # Suns
    "Kevin Durant": "凯文-杜兰特", "Devin Booker": "德文-布克",
    "Bradley Beal": "布拉德利-比尔", "Jusuf Nurkic": "尤素夫-努尔基奇",
    "Royce O'Neale": "罗伊斯-奥尼尔", "Grayson Allen": "格雷森-艾伦",
    "Oso Ighodaro": "奥索-伊戈达罗", "Nassir Little": "纳西尔-利特尔",
    "Bol Bol": "博尔-博尔", "Collin Gillespie": "科林-吉莱斯皮",
    "Jalen Green": "杰伦-格林", "Jusuf": "努尔基奇",

    # Timberwolves
    "Anthony Edwards": "安东尼-爱德华兹", "Karl-Anthony Towns": "卡尔-安东尼-唐斯",
    "Rudy Gobert": "鲁迪-戈贝尔", "Mike Conley": "迈克-康利",
    "Jaden McDaniels": "杰登-麦克丹尼尔斯", "Naz Reid": "纳兹-里德",
    "Nickeil Alexander-Walker": "尼基尔-亚历山大-沃克",
    "Kyle Anderson": "凯尔-安德森", "Donte DiVincenzo": "唐特-迪温琴佐",

    # 76ers
    "Joel Embiid": "乔尔-恩比德", "Tyrese Maxey": "泰雷斯-马克西",
    "Paul George": "保罗-乔治", "Nicolas Batum": "尼古拉斯-巴图姆",
    "Kyle Lowry": "凯尔-洛瑞", "Reggie Jackson": "雷吉-杰克逊",
    "Marcus Morris": "马库斯-莫里斯", "KJ Martin": "K.J.-马丁",
    "Justin Edwards": "贾斯汀-爱德华兹", "Jabari Parker": "贾巴里-帕克",
    "Dominick Barlow": "多米尼克-巴洛", "Adem Bona": "阿德姆-博纳",
    "Quentin Grimes": "昆廷-格里姆斯", "VJ Edgecombe": "V.J.-埃奇科姆",
    "Trendon Watford": "特伦登-沃特福德", "Jeffrey Carlin": "杰弗里-卡林",

    # Nuggets
    "Nikola Jokic": "尼古拉-约基奇", "Jamal Murray": "贾马尔-穆雷",
    "Michael Porter Jr.": "小迈克尔-波特", "Aaron Gordon": "阿龙-戈登",
    "Kentavious Caldwell-Pope": "肯塔维厄斯-考德威尔-波普",
    "Russell Westbrook": "拉塞尔-威斯布鲁克", "DeAndre Jordan": "德安德烈-乔丹",
    "Christian Braun": "克里斯蒂安-布劳恩", "Peyton Watson": "佩顿-沃特森",
    "Julius Randle": "朱利叶斯-兰德尔", "Davon Reed": "达文-里德",

    # Spurs
    "Harrison Barnes": "哈里森-巴恩斯", "Victor Wembanyama": "维克托-温班亚玛",
    "De'Aaron Fox": "德阿龙-福克斯", "Stephon Castle": "斯蒂芬-卡斯尔",
    "Chris Paul": "克里斯-保罗", "Harrison Barnes": "哈里森-巴恩斯",
    "Keldon Johnson": "凯尔登-约翰逊", "Devin Vassell": "德文-瓦塞尔",
    "Jeremy Sochan": "杰里米-索坎", "Zach Collins": "扎克-柯林斯",
    "Julian Champagnie": "朱利安-尚帕尼", "Blake Wesley": "布莱克-韦斯利",
    "Kelly Olynyk": "凯利-奥利尼克", "Lindy Waters III": "林迪-沃特斯",
    "Bismack Biyombo": "俾斯麦-比永博", "Mason Plumlee": "梅森-普拉姆利",
    "Jordan McLaughlin": "乔丹-麦克劳克林", "Dylan Harper": "迪伦-哈珀",

    # Kings
    "De'Aaron Fox": "德阿龙-福克斯", "Domantas Sabonis": "多曼塔斯-萨博尼斯",
    "Keegan Murray": "基根-穆雷", "Kevin Huerter": "凯文-赫尔特",
    "Malik Monk": "马利克-蒙克", "Trey Lyles": "特雷-莱尔斯",
    "Keon Ellis": "基恩-埃利斯", "Kris Dunn": "克里斯-邓恩",
    "Carter Bryant": "卡特-布莱恩特", "Markieff Morris": "马基夫-莫里斯",
    "Luke Kornet": "卢克-科尔内特", "Anton Watson": "安东-沃特森",
}

def translate_name(name):
    """Translate English name to Chinese."""
    if not name:
        return name

    # Clean up the name first
    name = name.strip()

    # Check exact match
    if name in PLAYER_NAMES_CN:
        return PLAYER_NAMES_CN[name]

    # Try to match with different variations
    # Remove suffixes like Jr., Sr., III, II, numbers
    clean_name = name
    for suffix in [' Jr.', ' Jr', ' Sr.', ' Sr', ' III', ' II', ' IV', ' V']:
        if suffix in clean_name:
            clean_name = clean_name.replace(suffix, '').strip()
            break

    # Try matching clean name
    if clean_name in PLAYER_NAMES_CN:
        return PLAYER_NAMES_CN[clean_name]

    # Try partial match
    for eng, cn in PLAYER_NAMES_CN.items():
        eng_clean = eng
        for suffix in [' Jr.', ' Jr', ' Sr.', ' Sr', ' III', ' II']:
            eng_clean = eng_clean.replace(suffix, '').strip()

        if eng_clean in name or name in eng_clean:
            return cn

    # Return original if no match
    return name

def parse_boxscore_data():
    """Parse the previously saved boxscore data and add Chinese names."""

    with open('nba_boxscore_data.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    team_codes = {
        'MIA': '热火', 'CHA': '黄蜂', 'OKC': '雷霆', 'ORL': '魔术',
        'DET': '活塞', 'WSH': '奇才', 'IND': '步行者', 'NY': '尼克斯',
        'CLE': '骑士', 'MIL': '雄鹿', 'PHX': '太阳', 'MIN': '森林狼',
        'PHI': '76人', 'DEN': '掘金', 'SA': '马刺', 'SAC': '国王'
    }

    all_games = []

    for game in data['games']:
        rows = game['player_rows']

        # Get teams
        teams = {}
        for row in rows:
            if len(row) == 6:
                code = row[0][-3:]
                teams[code] = team_codes.get(code, code)

        team_list = list(teams.keys())

        # Collect player names (rows with # followed by name)
        player_names = []
        for row in rows:
            if len(row) == 1 and '#' in str(row[0]):
                name = row[0].split('#')[0]
                # Clean name - remove extra full name repetition
                parts = name.split()
                if len(parts) >= 2:
                    # Check if name is repeated (e.g., "Tyler HerroT. Herro")
                    for i, p in enumerate(parts):
                        if p.startswith(p[0].upper()) and i > 0:
                            # This is a repeated short name, take up to here
                            name = ' '.join(parts[:i])
                            break
                player_names.append(name.strip())

        # Collect stat rows (rows starting with a number)
        stat_rows = []
        for row in rows:
            if len(row) >= 13 and row[0].isdigit():
                stat_rows.append(row)

        # Assign players to teams and stats
        # Each team typically has 10-15 players
        n_players = len(player_names)
        n_stats = len(stat_rows)

        # Teams in order from the data
        team1_code = team_list[0] if len(team_list) > 0 else 'UNK'
        team2_code = team_list[1] if len(team_list) > 1 else 'UNK'
        team1_name = teams.get(team1_code, team1_code)
        team2_name = teams.get(team2_code, team2_code)

        # Split players roughly in half for each team
        # But actually NBA has ~15 players per team
        # The first team (home) comes first in the player list

        parsed_players = []

        # We know: 5 starters + bench players for team 1, then 5 starters + bench for team 2
        # And stats come after for team totals

        # Let's try to figure out which team by looking at the stat values
        # or just use the position

        idx_players = 0
        idx_stats = 0

        # Process all players and stats
        # Each player name row is followed by a stats row
        # But there are markers like "starters", "bench", "team"

        # Better approach: pair consecutive name-row and stat-row
        i = 0
        current_team_idx = 0  # 0 = team1, 1 = team2
        players_by_team = [[], []]

        while i < len(rows):
            row = rows[i]

            # Check if this is a player name row
            if len(row) == 1 and '#' in str(row[0]):
                name_raw = row[0].split('#')[0]
                # Clean name
                name = name_raw.strip()
                # Try to get stats from next row
                if i + 1 < len(rows) and len(rows[i+1]) >= 13 and rows[i+1][0].isdigit():
                    stats = rows[i+1]
                    # Determine which team based on index
                    # Approximately half each
                    if idx_players < n_players // 2:
                        team_idx = 0
                    else:
                        team_idx = 1

                    pts = int(stats[1]) if stats[1].isdigit() else 0

                    players_by_team[team_idx].append({
                        'name_en': name,
                        'name_cn': translate_name(name),
                        'min': stats[0],
                        'pts': stats[1],
                        'fg': stats[2],
                        '3pt': stats[3],
                        'ft': stats[4],
                        'reb': stats[7],
                        'ast': stats[8],
                        'stl': stats[9],
                        'blk': stats[10],
                        'to': stats[11],
                        'pf': stats[12],
                    })
                    idx_players += 1
                    i += 2
                    continue

            i += 1

        all_games.append({
            'game_id': game['game_id'],
            'team1': team1_name,
            'team2': team2_name,
            'team1_code': team1_code,
            'team2_code': team2_code,
            'players': players_by_team
        })

    return all_games

def main():
    games = parse_boxscore_data()

    # Generate Markdown
    md_content = "# NBA 2026年3月17日 比赛数据\n\n"

    for idx, game in enumerate(games):
        team1, team2 = game['team1'], game['team2']
        players = game['players']

        md_content += f"## 第{idx+1}场: {team1} vs {team2}\n\n"

        # Team 1 players
        md_content += f"### {team1}\n\n"
        md_content += "| 球员 | 时间 | 得分 | 篮板 | 助攻 | 抢断 | 盖帽 | 失误 | 投篮 | 三分 | 罚球 |\n"
        md_content += "|------|------|------|------|------|------|------|------|------|------|------|\n"

        for p in players[0]:
            md_content += f"| {p['name_cn']} | {p['min']} | {p['pts']} | {p['reb']} | {p['ast']} | {p['stl']} | {p['blk']} | {p['to']} | {p['fg']} | {p['3pt']} | {p['ft']} |\n"

        # Team 2 players
        md_content += f"\n### {team2}\n\n"
        md_content += "| 球员 | 时间 | 得分 | 篮板 | 助攻 | 抢断 | 盖帽 | 失误 | 投篮 | 三分 | 罚球 |\n"
        md_content += "|------|------|------|------|------|------|------|------|------|------|------|\n"

        for p in players[1]:
            md_content += f"| {p['name_cn']} | {p['min']} | {p['pts']} | {p['reb']} | {p['ast']} | {p['stl']} | {p['blk']} | {p['to']} | {p['fg']} | {p['3pt']} | {p['ft']} |\n"

        md_content += "\n---\n\n"

    # Save markdown
    with open('nba_20260317_cn.md', 'w', encoding='utf-8') as f:
        f.write(md_content)

    print("Generated nba_20260317_cn.md")
    print("\nSample output:\n")
    print(md_content[:2000])

if __name__ == "__main__":
    main()
