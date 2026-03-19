"""
Parse NBA boxscore data with correct pairing and Chinese names.
"""
import json

# NBA player name translation map
PLAYER_NAMES_CN = {
    "Kel'el Ware": "凯尔-韦尔", "Norman Powell": "诺曼-鲍威尔",
    "Davion Mitchell": "达维恩-米切尔", "Tyler Herro": "泰勒-希罗",
    "Pelle Larsson": "佩勒-拉尔森", "Simone Fontecchio": "西蒙-丰特乔",
    "Myron Gardner": "迈伦-加德纳", "Keshad Johnson": "凯沙德-约翰逊",
    "Jaime Jaquez Jr.": "海梅-哈克斯", "Vladislav Goldin": "弗拉迪斯拉夫-戈尔丁",
    "Dru Smith": "德鲁-史密斯", "Jahmir Young": "贾米尔-杨",
    "Kasparas Jakucionis": "卡斯帕拉斯-雅库西奥尼斯", "Nikola Jovic": "尼古拉-约维奇",
    "Bam Adebayo": "巴姆-阿德巴约",

    "Isaiah Hartenstein": "以赛亚-哈尔滕施泰因", "Chet Holmgren": "切特-霍姆格伦",
    "Shai Gilgeous-Alexander": "谢伊-吉尔杰斯-亚历山大",
    "Luguentz Dort": "卢根特-多特", "Ajay Mitchell": "阿杰-米切尔",
    "Jaylin Williams": "杰林-威廉姆斯", "Alex Caruso": "亚历克斯-卡鲁索",
    "Isaiah Joe": "以赛亚-乔", "Aaron Wiggins": "阿龙-威金斯",
    "Cason Wallace": "卡森-华莱士", "Jared McCain": "贾雷德-麦克莱恩",
    "Payton Sandfort": "佩顿-桑德福特", "Kenrich Williams": "肯里奇-威廉姆斯",

    "Tobias Harris": "托拜亚斯-哈里斯", "Duncan Robinson": "邓肯-罗宾逊",
    "Jalen Duren": "杰伦-杜伦", "Cade Cunningham": "卡德-坎宁安",
    "Ausar Thompson": "奥萨尔-汤普森", "Paul Reed": "保罗-里德",
    "Ronald Holland II": "小罗纳德-霍兰德", "Javonte Green": "贾文特-格林",
    "Caris LeVert": "卡里斯-勒弗特", "Kevin Huerter": "凯文-赫尔特",
    "Marcus Sasser": "马库斯-萨瑟", "Daniss Jenkins": "丹尼斯-詹金斯",
    "Tolu Smith": "托卢-史密斯",

    "Obi Toppin": "奥比-托平", "Jalen Slawson": "杰伦-斯劳森",
    "Jay Huff": "杰伊-哈夫", "Ben Sheppard": "本-谢泼德",
    "Quenton Jackson": "昆顿-杰克逊", "Kam Jones": "卡姆-琼斯",
    "Jarace Walker": "杰雷斯-沃克", "Ivica Zubac": "伊维卡-祖巴茨",
    "T.J. McConnell": "T.J.-麦康奈尔", "Aaron Nesmith": "阿龙-内史密斯",
    "Kobe Brown": "科比-布朗",

    "Dean Wade": "迪恩-韦德", "Evan Mobley": "埃文-莫布利",
    "James Harden": "詹姆斯-哈登", "Donovan Mitchell": "多诺万-米切尔",
    "Sam Merrill": "萨姆-梅里尔", "Thomas Bryant": "托马斯-布莱恩特",
    "Dennis Schroder": "丹尼斯-施罗德", "Max Strus": "马克斯-斯特鲁斯",
    "Jaylon Tyson": "杰隆-泰森", "Keon Ellis": "基恩-埃利斯",

    "Royce O'Neale": "罗伊斯-奥尼尔", "Oso Ighodaro": "奥索-伊戈达罗",
    "Devin Booker": "德文-布克", "Collin Gillespie": "科林-吉莱斯皮",
    "Jalen Green": "杰伦-格林", "Isaiah Livers": "以赛亚-利弗斯",
    "Haywood Highsmith": "海伍德-海史密斯", "Ryan Dunn": "瑞安-邓恩",
    "Rasheer Fleming": "拉希尔-弗莱明", "Khaman Maluach": "卡曼-马卢阿奇",
    "Jordan Goodwin": "乔丹-古德温", "Jamaree Bouyea": "贾马雷-布耶亚",
    "Amir Coffey": "阿米尔-科菲",

    "Justin Edwards": "贾斯汀-爱德华兹", "Dominick Barlow": "多米尼克-巴洛",
    "Adem Bona": "阿德姆-博纳", "Quentin Grimes": "昆廷-格里姆斯",
    "VJ Edgecombe": "V.J.-埃奇科姆", "Trendon Watford": "特伦登-沃特福德",
    "MarJon Beauchamp": "马乔恩-博尚", "Dalen Terry": "达伦-特里",
    "Andre Drummond": "安德烈-德拉蒙德", "Cameron Payne": "卡梅隆-佩恩",
    "Kyle Lowry": "凯尔-洛瑞",

    "Harrison Barnes": "哈里森-巴恩斯", "Julian Champagnie": "朱利安-尚帕尼",
    "Victor Wembanyama": "维克托-温班亚玛", "De'Aaron Fox": "德阿龙-福克斯",
    "Stephon Castle": "斯蒂芬-卡斯尔", "Kelly Olynyk": "凯利-奥利尼克",
    "Lindy Waters III": "林迪-沃特斯", "Keldon Johnson": "凯尔登-约翰逊",
    "Carter Bryant": "卡特-布莱恩特", "Bismack Biyombo": "俾斯麦-比永博",
    "Luke Kornet": "卢克-科尔内特", "Jordan McLaughlin": "乔丹-麦克劳克林",
    "Dylan Harper": "迪伦-哈珀", "Mason Plumlee": "梅森-普拉姆利",
}

def translate_name(name):
    if not name:
        return name
    name = name.strip()
    if name in PLAYER_NAMES_CN:
        return PLAYER_NAMES_CN[name]
    # Try partial match
    for eng, cn in PLAYER_NAMES_CN.items():
        eng_clean = eng.replace(' Jr.', '').replace(' Sr.', '').replace(' III', '').replace(' II', '')
        if eng_clean in name or name in eng_clean:
            return cn
    return name

def parse_name(name_raw):
    """Parse player name from raw ESPN format."""
    if '#' not in name_raw:
        return name_raw
    name = name_raw.split('#')[0].strip()
    return name

def main():
    with open('nba_boxscore_data.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    team_names = {
        'MIA': '热火', 'CHA': '黄蜂', 'OKC': '雷霆', 'ORL': '魔术',
        'DET': '活塞', 'WSH': '奇才', 'IND': '步行者', 'NY': '尼克斯',
        'CLE': '骑士', 'MIL': '雄鹿', 'PHX': '太阳', 'MIN': '森林狼',
        'PHI': '76人', 'DEN': '掘金', 'SA': '马刺', 'SAC': '国王'
    }

    md = "# NBA 2026年3月17日 比赛数据\n\n"

    game_titles = {
        '401810846': ('热火', '黄蜂', '106', '136'),
        '401810847': ('雷霆', '魔术', '113', '108'),
        '401810848': ('活塞', '奇才', '130', '117'),
        '401810849': ('步行者', '尼克斯', '110', '136'),
        '401810850': ('骑士', '雄鹿', '123', '116'),
        '401810851': ('太阳', '森林狼', '104', '116'),
        '401810852': ('76人', '掘金', '96', '124'),
        '401810853': ('马刺', '国王', '132', '104'),
    }

    for idx, game in enumerate(data['games']):
        game_id = game['game_id']
        t1, t2, s1, s2 = game_titles.get(game_id, ('主队', '客队', '?', '?'))

        md += f"## 第{idx+1}场: {t1} vs {t2}\n"
        md += f"**比分: {s1} - {s2}**\n\n"

        rows = game['player_rows']

        # Collect player names (rows with # in single-element list)
        player_names = []
        for row in rows:
            if len(row) == 1 and '#' in str(row[0]):
                player_names.append(parse_name(row[0]))

        # Collect stat rows (rows starting with digit)
        stat_rows = []
        for row in rows:
            if len(row) >= 13 and row[0].isdigit():
                stat_rows.append(row)

        # Split players and stats roughly in half
        n_players = len(player_names)
        n_stats = len(stat_rows)

        # Assign: first half players = team1, second half = team2
        half_p = n_players // 2
        half_s = n_stats // 2

        # Team 1
        md += f"### {t1}\n\n"
        md += "| 球员 | 时间 | 得分 | 篮板 | 助攻 | 投篮 | 三分 | 罚球 |\n"
        md += "|------|------|------|------|------|------|------|------|\n"

        for i in range(min(half_p, len(stat_rows[:half_s]))):
            if i < len(player_names):
                name_en = player_names[i]
                name_cn = translate_name(name_en)
            else:
                name_en = f"Player{i+1}"
                name_cn = name_en
            s = stat_rows[i]
            md += f"| {name_cn} | {s[0]} | {s[1]} | {s[7]} | {s[8]} | {s[2]} | {s[3]} | {s[4]} |\n"

        # Team 2
        md += f"\n### {t2}\n\n"
        md += "| 球员 | 时间 | 得分 | 篮板 | 助攻 | 投篮 | 三分 | 罚球 |\n"
        md += "|------|------|------|------|------|------|------|------|\n"

        for i in range(min(n_players - half_p, len(stat_rows[half_s:]))):
            idx_p = half_p + i
            idx_s = half_s + i
            if idx_p < len(player_names) and idx_s < len(stat_rows):
                name_en = player_names[idx_p]
                name_cn = translate_name(name_en)
                s = stat_rows[idx_s]
                md += f"| {name_cn} | {s[0]} | {s[1]} | {s[7]} | {s[8]} | {s[2]} | {s[3]} | {s[4]} |\n"

        md += "\n---\n\n"

    # Save
    with open('nba_20260317.md', 'w', encoding='utf-8') as f:
        f.write(md)

    print("Generated nba_20260317.md")

    # Also print to console
    print("\n" + md)

if __name__ == "__main__":
    main()
