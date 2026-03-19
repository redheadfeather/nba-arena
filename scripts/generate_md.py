"""
Generate clean Markdown from scraped Basketball Reference data.
Properly handles DNP (Did Not Play) status.
"""
import json

# Team mapping
TEAM_DISPLAY = {
    'MIA': ('热火', 'Heat'), 'CHO': ('黄蜂', 'Hornets'),
    'OKC': ('雷霆', 'Thunder'), 'ORL': ('魔术', 'Magic'),
    'DET': ('活塞', 'Pistons'), 'WAS': ('奇才', 'Wizards'),
    'IND': ('步行者', 'Pacers'), 'NYK': ('尼克斯', 'Knicks'),
    'CLE': ('骑士', 'Cavaliers'), 'MIL': ('雄鹿', 'Bucks'),
    'PHO': ('太阳', 'Suns'), 'MIN': ('森林狼', 'Timberwolves'),
    'PHI': ('76人', '76ers'), 'DEN': ('掘金', 'Nuggets'),
    'SAS': ('马刺', 'Spurs'), 'SAC': ('国王', 'Kings'),
}

# Game scores
GAME_SCORES = {
    'MIA-CHO': ('热火', '黄蜂', '106', '136'),
    'PHI-DEN': ('76人', '掘金', '96', '124'),
    'CLE-MIL': ('骑士', '雄鹿', '123', '116'),
    'PHO-MIN': ('太阳', '森林狼', '104', '116'),
    'IND-NYK': ('步行者', '尼克斯', '110', '136'),
    'OKC-ORL': ('雷霆', '魔术', '113', '108'),
    'SAS-SAC': ('马刺', '国王', '132', '104'),
    'DET-WAS': ('活塞', '奇才', '130', '117'),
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
    "Lindy Waters III": "林迪-沃特斯", "LaMelo Ball": "拉梅洛-鲍尔",
    "Miles Bridges": "迈尔斯-布里奇斯", "Brandon Miller": "布兰登-米勒",
    "Coby White": "科比-怀特", "Grant Williams": "格兰特-威廉姆斯",

    "Paolo Banchero": "保罗-班凯罗", "Franz Wagner": "弗朗茨-瓦格纳",
    "Jalen Suggs": "杰伦-萨格斯", "Cole Anthony": "科尔-安东尼",
    "Moritz Wagner": "莫里茨-瓦格纳", "Joe Ingles": "乔-英格尔斯",
    "Gary Harris": "加里-哈里斯", "Jonathan Isaac": "乔纳森-艾萨克",
    "Wendell Carter Jr.": "温德尔-卡特", "Jett Howard": "杰特-霍华德",
    "Kevon Looney": "凯文-鲁尼", "Patrick Beverley": "帕特里克-贝弗利",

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
    "Alex Sarr": "亚历山大-萨尔", "A.J. Green": "A.J.-格林", "AJ Green": "A.J.-格林",
    "Jonas Valanciunas": "乔纳斯-瓦兰丘纳斯", "Corey Kispert": "科里-基斯珀特",
    "Deni Avdija": "丹尼-阿夫迪贾", "Malik Monk": "马利克-蒙克",

    "Tyrese Haliburton": "泰雷斯-哈利伯顿", "Pascal Siakam": "帕斯卡尔-西亚卡姆",
    "Myles Turner": "迈尔斯-特纳", "Obi Toppin": "奥比-托平",
    "T.J. McConnell": "T.J.-麦康奈尔", "Aaron Nesmith": "阿龙-内史密斯",
    "Jarace Walker": "杰雷斯-沃克", "Ivica Zubac": "伊维卡-祖巴茨",
    "Kobe Brown": "科比-布朗", "Jalen Smith": "杰伦-史密斯",
    "Ben Sheppard": "本-谢泼德", "Quenton Jackson": "昆顿-杰克逊",

    "OG Anunoby": "OG-阿努诺比", "Jalen Brunson": "杰伦-布伦森",
    "Mikal Bridges": "米卡尔-布里奇斯", "Josh Hart": "乔什-哈特",
    "Karl-Anthony Towns": "卡尔-安东尼-唐斯", "Donte DiVincenzo": "唐特-迪温琴佐",
    "Anfernee Simons": "安芬尼-西蒙斯", "Julius Randle": "朱利叶斯-兰德尔",
    "Miles McBride": "迈尔斯-麦克布赖德", "Precious Achiuwa": "普雷舍斯-阿丘瓦",

    "Dean Wade": "迪恩-韦德", "Evan Mobley": "埃文-莫布利",
    "James Harden": "詹姆斯-哈登", "Donovan Mitchell": "多诺万-米切尔",
    "Sam Merrill": "萨姆-梅里尔", "Isaac Okoro": "艾萨克-奥科罗",
    "Darius Garland": "达里厄斯-加兰", "Jarrett Allen": "贾勒特-艾伦",
    "Ty Jerome": "泰-杰罗姆", "Tristan Thompson": "特里斯坦-汤普森",
    "Max Strus": "马克斯-斯特鲁斯", "Dennis Schroder": "丹尼斯-施罗德", "Dennis Schröder": "丹尼斯-施罗德",
    "Jaylon Tyson": "杰隆-泰森", "Keon Ellis": "基恩-埃利斯",
    "Thomas Bryant": "托马斯-布莱恩特",

    "Kevin Durant": "凯文-杜兰特", "Devin Booker": "德文-布克",
    "Bradley Beal": "布拉德利-比尔", "Jusuf Nurkic": "尤素夫-努尔基奇",
    "Royce O'Neale": "罗伊斯-奥尼尔", "Grayson Allen": "格雷森-艾伦",
    "Oso Ighodaro": "奥索-伊戈达罗", "Nassir Little": "纳西尔-利特尔",
    "Bol Bol": "博尔-博尔", "Collin Gillespie": "科林-吉莱斯皮",
    "Jalen Green": "杰伦-格林", "Ryan Dunn": "瑞安-邓恩",
    "Rasheer Fleming": "拉希尔-弗莱明", "Khaman Maluach": "卡曼-马卢阿奇",
    "Jordan Goodwin": "乔丹-古德温", "Jamaree Bouyea": "贾马雷-布耶亚",
    "Amir Coffey": "阿米尔-科菲", "Haywood Highsmith": "海伍德-海史密斯",

    "Anthony Edwards": "安东尼-爱德华兹", "Rudy Gobert": "鲁迪-戈贝尔",
    "Mike Conley": "迈克-康利", "Jaden McDaniels": "杰登-麦克丹尼尔斯",
    "Naz Reid": "纳兹-里德", "Nickeil Alexander-Walker": "尼基尔-亚历山大-沃克",
    "Kyle Anderson": "凯尔-安德森", "Jordan McLaughlin": "乔丹-麦克劳克林",

    "Joel Embiid": "乔尔-恩比德", "Tyrese Maxey": "泰雷斯-马克西",
    "Paul George": "保罗-乔治", "Nicolas Batum": "尼古拉斯-巴图姆",
    "Kyle Lowry": "凯尔-洛瑞", "Reggie Jackson": "雷吉-杰克逊",
    "Marcus Morris": "马库斯-莫里斯", "KJ Martin": "K.J.马丁",
    "Justin Edwards": "贾斯汀-爱德华兹", "Jabari Parker": "贾巴里-帕克",
    "Adem Bona": "阿德姆-博纳", "Quentin Grimes": "昆廷-格里姆斯",
    "VJ Edgecombe": "V.J.埃奇科姆",

    "Nikola Jokic": "尼古拉-约基奇", "Nikola Jokić": "尼古拉-约基奇",
    "Nikola Jovic": "尼古拉-约维奇", "Nikola Jović": "尼古拉-约维奇",
    "Jonas Valanciunas": "乔纳斯-瓦兰丘纳斯", "Jonas Valančiūnas": "乔纳斯-瓦兰丘纳斯",
    "Kasparas Jakucionis": "卡斯帕拉斯-雅库西奥尼斯", "Kasparas Jakučionis": "卡斯帕拉斯-雅库西奥尼斯",
    "Jamal Murray": "贾马尔-穆雷",
    "Michael Porter Jr.": "小迈克尔-波特", "Aaron Gordon": "阿龙-戈登",
    "Kentavious Caldwell-Pope": "肯塔维厄斯-考德威尔-波普",
    "Russell Westbrook": "拉塞尔-威斯布鲁克", "DeAndre Jordan": "德安德烈-乔丹",
    "Christian Braun": "克里斯蒂安-布劳恩", "Peyton Watson": "佩顿-沃特森",
    "Dalen Terry": "达伦-特里", "Andre Drummond": "安德烈-德拉蒙德",
    "Cameron Payne": "卡梅隆-佩恩",

    "Harrison Barnes": "哈里森-巴恩斯", "Victor Wembanyama": "维克托-温班亚玛",
    "De'Aaron Fox": "德阿龙-福克斯", "Stephon Castle": "斯蒂芬-卡斯尔",
    "Chris Paul": "克里斯-保罗", "Devin Vassell": "德文-瓦塞尔",
    "Keldon Johnson": "凯尔登-约翰逊", "Jeremy Sochan": "杰里米-索坎",
    "Zach Collins": "扎克-柯林斯", "Julian Champagnie": "朱利安-尚帕尼",
    "Blake Wesley": "布莱克-韦斯利", "Mason Plumlee": "梅森-普拉姆利",
    "Dylan Harper": "迪伦-哈珀", "Kelly Olynyk": "凯利-奥利尼克",
    "Bismack Biyombo": "俾斯麦-比永博", "Luke Kornet": "卢克-科尔内特",

    "Domantas Sabonis": "多曼塔斯-萨博尼斯", "Keegan Murray": "基根-穆雷",
    "Trey Lyles": "特雷-莱尔斯", "Kris Dunn": "克里斯-邓恩",
    "Carter Bryant": "卡特-布莱恩特", "Markieff Morris": "马基夫-莫里斯",
    "Anton Watson": "安东-沃特森", "DeMar DeRozan": "德马尔-德罗赞",

    # Missing players
    "Andre Jackson Jr.": "安德烈-杰克逊", "Anthony Gill": "安东尼-吉尔",
    "Ariel Hukporti": "阿里尔-胡普尔蒂", "Ayo Dosunmu": "阿约-多苏姆努",
    "Bobby Portis": "鲍比-波蒂斯", "Bones Hyland": "博尼-海兰",
    "Bub Carrington": "巴布-卡林顿", "Cam Thomas": "卡姆-托马斯",
    "Cameron Johnson": "卡梅隆-约翰逊", "Cormac Ryan": "科马克-瑞安",
    "Daeqwon Plowden": "达eqwon-普洛登", "Desmond Bane": "德斯蒙德-贝恩",
    "Devin Carter": "德文-卡特", "Dillon Jones": "迪龙-琼斯",
    "Dominick Barlow": "多米尼克-巴洛", "Doug McDermott": "道格-麦克德莫特",
    "Dylan Cardwell": "迪伦-卡德韦尔", "Gary Trent Jr.": "小加里-特伦特",
    "Goga Bitadze": "戈加-比塔泽", "Isaiah Livers": "以赛亚-利弗斯",
    "Jaden Hardy": "杰登-哈迪", "Jalen Pickett": "杰伦-皮基特",
    "Jalen Slawson": "杰伦-斯劳森", "Jamal Cain": "贾马尔-凯恩",
    "Jamir Watkins": "贾米尔-沃特金斯", "Jase Richardson": "贾斯-理查森",
    "Jay Huff": "杰伊-哈夫", "Jaylen Clark": "杰伦-克拉克",
    "Jericho Sims": "杰里科-西姆斯", "Jevon Carter": "杰冯-卡特",
    "Jonas Valančiūnas": "乔纳斯-瓦兰丘纳斯", "Jordan Clarkson": "乔丹-克拉克森",
    "Jose Alvarado": "乔泽-阿尔瓦拉多", "Josh Green": "乔什-格林",
    "Julian Strawther": "朱利安-斯特劳瑟", "Justin Champagnie": "贾斯汀-尚帕尼",
    "Kam Jones": "卡姆-琼斯", "Kasparas Jakučionis": "卡斯帕拉斯-雅库西奥尼斯",
    "Kevin McCullar Jr.": "小凯文-麦科勒姆", "Kevin Porter Jr.": "小凯文-波特",
    "Killian Hayes": "基利安-海耶斯", "Kon Knueppel": "康-克努佩尔",
    "Landry Shamet": "兰德里-沙梅特", "Larry Nance Jr.": "小拉里-南斯",
    "MarJon Beauchamp": "马乔恩-博champ", "Maxime Raynaud": "马克西姆-雷诺",
    "Micah Potter": "米卡-波特", "Mitchell Robinson": "米切尔-罗宾逊",
    "Mohamed Diawara": "穆罕默德-迪亚瓦拉", "Moussa Diabaté": "穆萨-迪亚巴特",
    "Nae'Qwan Tomlin": "奈夸万-汤姆林", "Nikola Jokić": "尼古拉-约基奇",
    "Nikola Jović": "尼古拉-约维奇", "Nique Clifford": "尼科-克利福德",
    "Noah Penda": "诺亚-彭达", "Ousmane Dieng": "乌斯曼-迪恩",
    "Pacôme Dadiet": "帕科姆-达迪特", "Pat Connaughton": "帕特-康诺顿",
    "Payton Sandfort": "佩顿-桑德福特", "Pete Nance": "皮特-南斯",
    "Riley Minix": "莱利-米尼克斯", "Rocco Zikarsky": "罗科-济卡尔斯基",
    "Ron Holland": "罗恩-霍兰德", "Ryan Kalkbrenner": "瑞安-卡尔克伦纳",
    "Ryan Rollins": "瑞安-罗林斯", "Sharife Cooper": "沙里夫-库珀",
    "Sion James": "锡安-詹姆斯", "Spencer Jones": "斯宾塞-琼斯",
    "Taurean Prince": "陶瑞安-普林斯", "Terrence Shannon Jr.": "小特伦斯-香农",
    "Thanasis Antetokounmpo": "萨纳西斯-阿德托昆博", "Tim Hardaway Jr.": "小蒂姆-哈达威",
    "Trae Young": "特雷-杨", "Tre Johnson": "特雷-约翰逊",
    "Tre Mann": "特雷-曼", "Trendon Watford": "特伦登-沃特福德",
    "Tristan Da Silva": "特里斯坦-达席尔瓦", "Tristan Enaruna": "特里斯坦-恩纳鲁纳",
    "Tristan Vukcevic": "特里斯坦-武克切维奇", "Tyler Kolek": "泰勒-科莱克",
    "Tyus Jones": "泰斯-琼斯", "Will Riley": "威尔-莱利",
    "Xavier Tillman Sr.": "老泽维尔-蒂尔曼", "Zeke Nnaji": "泽克-纳纳吉",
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
        name_clean = name.replace(' Jr.', '').replace(' Sr.', '').replace(' III', '').replace(' II', '')
        if eng_clean in name_clean or name_clean in eng_clean:
            return cn
    return name

def is_dnp(mp):
    """Check if player did not play."""
    if not mp:
        return True
    mp_lower = mp.lower()
    return 'did not' in mp_lower or 'dnp' in mp_lower

def main():
    with open('data/nba_complete.json', 'r', encoding='utf-8') as f:
        all_games = json.load(f)

    md = "# NBA 2026年3月17日 比赛数据\n\n"

    # Game info mapping
    game_info = [
        {'abbr1': 'MIA', 'abbr2': 'CHO'},
        {'abbr1': 'PHI', 'abbr2': 'DEN'},
        {'abbr1': 'CLE', 'abbr2': 'MIL'},
        {'abbr1': 'PHO', 'abbr2': 'MIN'},
        {'abbr1': 'IND', 'abbr2': 'NYK'},
        {'abbr1': 'OKC', 'abbr2': 'ORL'},
        {'abbr1': 'SAS', 'abbr2': 'SAC'},
        {'abbr1': 'DET', 'abbr2': 'WAS'},
    ]

    for idx, g in enumerate(all_games):
        info = game_info[idx]
        t1_abbr, t2_abbr = info['abbr1'], info['abbr2']

        score_key = f"{t1_abbr}-{t2_abbr}"
        if score_key in GAME_SCORES:
            t1_name, t2_name, s1, s2 = GAME_SCORES[score_key]
        else:
            t1_name = TEAM_DISPLAY.get(t1_abbr, (t1_abbr, t1_abbr))[0]
            t2_name = TEAM_DISPLAY.get(t2_abbr, (t2_abbr, t2_abbr))[0]
            s1, s2 = '?', '?'

        md += f"## 第{idx+1}场: {t1_name} vs {t2_name}\n"
        md += f"**比分: {s1} - {s2}**\n\n"

        # Split players by team abbreviation
        team1_players = []
        team2_players = []
        for p in g.get('players', []):
            if p['team_abbr'] == t1_abbr:
                team1_players.append(p)
            else:
                team2_players.append(p)

        # Sort: played first, then DNP
        def sort_key(p):
            return 0 if not is_dnp(p['mp']) else 1

        team1_players.sort(key=sort_key)
        team2_players.sort(key=sort_key)

        # Team 1
        md += f"### {t1_name}\n\n"
        md += "| # | 球员 | 时间 | 得分 | 篮板 | 助攻 | 投篮 | 三分 | 罚球 | 正负 | 状态 |\n"
        md += "|---|------|------|------|------|------|------|------|------|------|------|\n"

        for i, p in enumerate(team1_players, 1):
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

        # Team 2
        md += f"\n### {t2_name}\n\n"
        md += "| # | 球员 | 时间 | 得分 | 篮板 | 助攻 | 投篮 | 三分 | 罚球 | 正负 | 状态 |\n"
        md += "|---|------|------|------|------|------|------|------|------|------|------|\n"

        for i, p in enumerate(team2_players, 1):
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

    with open('output/nba_20260317_final.md', 'w', encoding='utf-8') as f:
        f.write(md)

    print("Generated nba_20260317_final.md")

    # Show first game summary
    lines = md.split('\n')
    print("\n--- First Game Preview ---")
    for line in lines[:50]:
        print(line)

if __name__ == "__main__":
    main()
