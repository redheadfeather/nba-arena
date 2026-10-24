"""ESPN structured JSON adapter. No browser, HTML parsing or scrape jobs."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from .api_client import DataUnavailable, parallel, warn

SITE = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba'
WEB = 'https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba'
CORE = 'https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba'
TEAM_NAMES = dict(zip(
    'ATL BOS BKN CHA CHI CLE DAL DEN DET GS HOU IND LAC LAL MEM MIA MIL MIN NO NY OKC ORL PHI PHX POR SAC SA TOR UTAH WSH'.split(),
    '老鹰 凯尔特人 篮网 黄蜂 公牛 骑士 独行侠 掘金 活塞 勇士 火箭 步行者 快船 湖人 灰熊 热火 雄鹿 森林狼 鹈鹕 尼克斯 雷霆 魔术 76人 太阳 开拓者 国王 马刺 猛龙 爵士 奇才'.split()))
STAT_KEYS = {'avgPoints': 'pts', 'points': 'pts', 'avgRebounds': 'reb', 'totalRebounds': 'reb', 'rebounds': 'reb',
             'avgAssists': 'ast', 'assists': 'ast', 'avgSteals': 'stl', 'steals': 'stl',
             'avgBlocks': 'blk', 'blocks': 'blk', 'avgTurnovers': 'tov', 'turnovers': 'tov',
             'gamesPlayed': 'gp', 'gamesStarted': 'gs', 'avgMinutes': 'min', 'minutes': 'min',
             'fieldGoalPct': 'fg_pct', 'threePointFieldGoalPct': 'three_pct', 'threePointPct': 'three_pct',
             'freeThrowPct': 'ft_pct', 'avgOffensiveRebounds': 'oreb', 'avgDefensiveRebounds': 'dreb',
             'avgFouls': 'pf', 'fouls': 'pf', 'plusMinus': 'pm', 'PER': 'per',
             'playerEfficiencyRating': 'per', 'trueShootingPct': 'ts_pct'}
LEADER_KEYS = {'pts': 'pointsPerGame', 'reb': 'reboundsPerGame', 'ast': 'assistsPerGame',
               'stl': 'stealsPerGame', 'blk': 'blocksPerGame', 'per': 'PER'}


def number(value):
    try:
        return float(str(value).replace(',', '').replace('%', ''))
    except (ValueError, TypeError):
        return None


def compact(name):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower())


def search_key(name):
    """Preserve Chinese characters while ignoring accents and name separators."""
    return ''.join(c for c in unicodedata.normalize('NFKD', name).casefold() if c.isalnum())


def game_status(event, competition):
    """Merge partial status objects and preserve actual provider clock values."""
    top = event.get('status') or {}
    detail = competition.get('status') or {}
    status = {**top, **detail}
    kind = {**top.get('type', {}), **detail.get('type', {})}
    name = kind.get('name', '')
    state = kind.get('state') or ('in' if name in ('STATUS_IN_PROGRESS', 'STATUS_HALFTIME', 'STATUS_END_PERIOD') else 'pre')
    if kind.get('completed') or name.startswith('STATUS_FINAL'):
        state = 'post'
    raw = status.get('displayClock')
    if raw is None or raw == '':
        seconds = number(status.get('clock'))
        if seconds is not None and seconds >= 0:
            raw = f'{int(seconds)//60}:{int(seconds)%60:02d}' if seconds.is_integer() else str(seconds)
        else:
            primary = str(kind.get('statusPrimary', ''))
            match = re.search(r'\d{1,2}:\d{2}(?:\.\d)?', kind.get('shortDetail', '') or kind.get('detail', ''))
            raw = primary if re.fullmatch(r'\d{1,2}:\d{2}(?:\.\d)?|\d+\.\d', primary) else match.group() if match else ''
    clock = str(raw).strip()
    if re.fullmatch(r'0+(?:\.0+)?|0+:0+(?:\.0+)?', clock):
        clock = '00:00'
    period = number(status.get('period'))
    return {'state': state, 'status': kind.get('shortDetail', ''), 'status_name': name,
            'period': int(period) if period is not None and period >= 0 else 0, 'clock': clock}


def team(data):
    abbr = data.get('abbreviation', '')
    logos = data.get('logos', [])
    return {'id': str(data.get('id', '')), 'abbr': abbr, 'name': TEAM_NAMES.get(abbr, data.get('shortDisplayName', abbr)),
            'name_en': data.get('displayName', ''), 'color': '#' + data.get('color', '46544b'),
            'logo': data.get('logo') or (logos[0].get('href', '') if logos else '')}


def category_stats(categories):
    result = {}
    for category in categories:
        for stat in category.get('stats', []):
            name = stat.get('name', '')
            if name in STAT_KEYS and (STAT_KEYS[name] not in result or name.startswith('avg')):
                result[STAT_KEYS[name]] = number(stat.get('value'))
    return result


def row_stats(names, values):
    result = {}
    for name, value in zip(names, values):
        if name in STAT_KEYS:
            result[STAT_KEYS[name]] = number(value)
        if '-' in name and '-' in str(value):
            pair = str(value).split('-')
            prefix = 'three' if 'Three' in name or 'three' in name else 'ft' if 'Free' in name or 'free' in name else 'fg'
            if len(pair) == 2:
                result[prefix + 'm'] = number(pair[0])
                result[prefix + 'a'] = number(pair[1])
    return result


class ESPNProvider:
    def __init__(self, client):
        self.client = client
        self.names = json.loads(Path(__file__).with_name('names.json').read_text(encoding='utf-8'))
        self.normalized_names = {compact(k): v for k, v in self.names.items()}
        index_path = Path(__file__).with_name('players.json')
        self.players = json.loads(index_path.read_text(encoding='utf-8'))['players'] if index_path.exists() else []

    def name(self, name):
        return self.names.get(name, self.normalized_names.get(compact(name), name))

    def athlete(self, data):
        name = data.get('displayName') or data.get('fullName', '')
        position = data.get('position', {})
        return {'id': str(data.get('id', '')), 'name': self.name(name), 'name_en': name,
                'image': data.get('headshot', {}).get('href', ''), 'position': position.get('abbreviation', ''),
                'jersey': data.get('jersey', ''), 'age': data.get('age'),
                'height': data.get('displayHeight', ''), 'weight': data.get('displayWeight', ''),
                'team': team(data.get('team', {})) if 'id' in data.get('team', {}) else None}

    def teams(self):
        data = self.client.get(SITE + '/teams?limit=100', 86400)
        items = data.get('sports', [{}])[0].get('leagues', [{}])[0].get('teams', [])
        if not items:
            raise DataUnavailable('球队数据暂不可用。')
        return [team(item['team']) for item in items]

    def game(self, event):
        comp = event.get('competitions', [{}])[0]
        sides = {}
        for item in comp.get('competitors', []):
            side = team(item.get('team', {}))
            side.update(score=number(item.get('score')), winner=item.get('winner', False),
                        quarters=[number(q.get('value', q.get('displayValue'))) for q in item.get('linescores', [])],
                        record=next((r.get('summary', '') for r in item.get('records', []) if r.get('type') == 'total'), ''),
                        leaders=[{'name': self.name(a.get('athlete', {}).get('displayName', '')), 'id': a.get('athlete', {}).get('id'),
                                  'value': a.get('displayValue'), 'category': group.get('name')} for group in item.get('leaders', []) for a in group.get('leaders', [])[:1]])
            sides[item.get('homeAway', '')] = side
        return {'id': str(event.get('id', '')), 'date': event.get('date', comp.get('date', '')),
                'name': event.get('name', ''), **game_status(event, comp),
                'venue': comp.get('venue', {}).get('fullName', ''),
                'home': sides.get('home'), 'away': sides.get('away')}

    def games(self, date):
        data = self.client.get(SITE + '/scoreboard?' + urlencode({'dates': date, 'limit': 100}), 30)
        return {'date': date, 'games': [self.game(e) for e in data.get('events', [])]}

    def game_detail(self, game_id):
        data = self.client.get(SITE + '/summary?' + urlencode({'event': game_id}), 10)
        header = data.get('header')
        if not header:
            raise DataUnavailable('该场比赛详情暂不可用。')
        result = self.game(header)
        result['boxscore'] = []
        for group in data.get('boxscore', {}).get('players', []):
            players = []
            for stats in group.get('statistics', []):
                for item in stats.get('athletes', []):
                    athlete = self.athlete(item['athlete'])
                    athlete.update(stats=row_stats(stats.get('keys', []), item.get('stats', [])),
                                   starter=item.get('starter', False), dnp=item.get('didNotPlay', False))
                    players.append(athlete)
            result['boxscore'].append({'team': team(group['team']), 'players': players})
        result['team_stats'] = [{'team': team(g['team']), 'stats': {s['name']: s.get('displayValue', '') for s in g.get('statistics', [])}}
                                for g in data.get('boxscore', {}).get('teams', [])]
        result['plays'] = [{'text': p.get('text', ''), 'period': p.get('period', {}).get('number'),
                            'clock': p.get('clock', {}).get('displayValue', '')} for p in data.get('plays', [])[-12:]]
        return result

    def standings(self, season):
        data = self.client.get('https://site.api.espn.com/apis/v2/sports/basketball/nba/standings?' + urlencode({'season': season}), 300)
        conferences = []
        for conf in data.get('children', []):
            rows = []
            for entry in conf.get('standings', {}).get('entries', []):
                values = {s['name']: s for s in entry.get('stats', [])}
                def val(name):
                    return values.get(name, {}).get('value')
                def display(name):
                    return values.get(name, {}).get('displayValue', '—')
                rows.append({'team': team(entry['team']), 'wins': val('wins'), 'losses': val('losses'),
                             'pct': val('winPercent'), 'gb': display('gamesBehind'), 'streak': display('streak'),
                             'last10': display('Last Ten Games'), 'home': display('Home'), 'away': display('Road'),
                             'ppg': val('avgPointsFor'), 'oppg': val('avgPointsAgainst'), 'diff': val('differential')})
            rows.sort(key=lambda r: (r['pct'] or 0, r['wins'] or 0), reverse=True)
            conferences.append({'name': '东部联盟' if 'East' in conf.get('name', '') else '西部联盟', 'rows': rows})
        return {'season': season, 'conferences': conferences}

    def search(self, query):
        key = search_key(query)
        if not key:
            return []
        matches = []
        for player in self.players:
            en = player['displayName']
            keys = (search_key(en), search_key(self.name(en)))
            score = max((100 if key == name else 80 if name.startswith(key) else 60 if key in name else 0) for name in keys)
            if score:
                matches.append((score, player))
        if matches:
            matches.sort(key=lambda match: (-match[0], not match[1].get('active', False), match[1]['displayName']))
            return [self.athlete(p) for _, p in matches[:10]]
        candidates = [en for en, cn in self.names.items() if key in search_key(cn)]
        # Search the provider in English after resolving Chinese names locally.
        def search(term):
            url = 'https://site.web.api.espn.com/apis/common/v3/search?' + urlencode({'query': term, 'limit': 15, 'type': 'player', 'sport': 'basketball', 'league': 'nba'})
            return self.client.get(url, 86400)
        results = parallel(search, candidates[:3] or [query])
        unique = {}
        for data in results:
            for p in data.get('items', []):
                if p.get('league') == 'nba' and p.get('type') == 'player':
                    unique[p['id']] = self.athlete(p)
        return list(unique.values())[:10]

    def player(self, player_id, season_type='regular'):
        root = WEB + '/athletes/' + player_id
        def fetch(part):
            return self.client.get(root + part, 3600)
        profile, data, overview = parallel(fetch, ['', '/stats?seasontype=' + ('3' if season_type == 'playoffs' else '2'), '/overview'])
        if not profile.get('athlete'):
            raise DataUnavailable('未找到该球员。')
        result = self.athlete(profile['athlete'])
        categories = {c['name']: c for c in data.get('categories', [])}
        average = categories.get('averages', {})
        totals = categories.get('totals', {})
        teams = data.get('teams', {})
        if isinstance(teams, list):
            teams = {str(t['id']): t for t in teams}
        else:
            teams = {str(t.get('id', key)): t for key, t in teams.items()}
        rows = []
        for row in average.get('statistics', []):
            season = row.get('season', {})
            team_id = str(row.get('teamId', ''))
            team_data = teams.get(team_id, {'id': team_id, 'abbreviation': 'TOT' if team_id in ('0', '-1') else ''})
            rows.append({'season': season.get('displayName', ''), 'year': season.get('year'),
                         'team': team(team_data), 'stats': row_stats(average.get('names', []), row.get('stats', []))})
        result.update(seasons=rows, season_type=season_type,
                      career=row_stats(average.get('names', []), average.get('totals', [])),
                      career_totals=row_stats(totals.get('names', []), totals.get('totals', [])),
                      awards=[{'name': a.get('name'), 'count': a.get('displayCount'), 'seasons': a.get('seasons', [])} for a in overview.get('awards', [])],
                      recent=self.recent_games(overview),
                      advanced=[{'label': label, 'value': value} for label, value in zip(categories.get('miscellaneous', {}).get('labels', []), categories.get('miscellaneous', {}).get('totals', []))])
        return result

    @staticmethod
    def recent_games(overview):
        log = overview.get('gameLog', {})
        groups = log.get('statistics', [])
        result = []
        for group in groups:
            for event in group.get('events', []):
                result.append({'date': event.get('gameDate', event.get('date', '')),
                               'stats': row_stats(group.get('names', []), event.get('stats', []))})
        return result

    def season_athlete(self, item, season):
        ref = item.get('$ref') or item.get('athlete', {}).get('$ref')
        data = self.client.get(ref, 86400)
        result = self.athlete(data)
        return result

    def team_detail(self, team_id, season):
        raw, stats, roster = parallel(lambda part: self.client.get(SITE + f'/teams/{team_id}' + part, 3600),
                                      ['', '/statistics?' + urlencode({'season': season}), '/roster?' + urlencode({'season': season})])
        if not raw.get('team'):
            raise DataUnavailable('未找到该球队。')
        result = team(raw['team'])
        season_players = self.season_players(season)
        players = [p for p in season_players if team_id in p['season_team_ids']]
        now = datetime.now(ZoneInfo('America/New_York'))
        current_year = now.year + (1 if now.month >= 10 else 0)
        current = roster.get('athletes', []) if season == current_year else []
        if current:
            # Site rosters are only populated for the current season. Join by ID,
            # including players who have yet to appear; never reuse for older years.
            stats_by_id = {p['id']: p['stats'] for p in season_players}
            players = [{**self.athlete(p), 'stats': stats_by_id.get(str(p['id']), {})} for p in current]
        players.sort(key=lambda p: p.get('stats', {}).get('pts') or 0, reverse=True)
        result.update(season=season, roster=players, stats=category_stats(stats.get('results', {}).get('stats', {}).get('categories', [])),
                      coach=' '.join([roster.get('coach', [{}])[0].get('firstName', ''), roster.get('coach', [{}])[0].get('lastName', '')]) if current and roster.get('coach') else '',
                      venue=raw['team'].get('franchise', {}).get('venue', {}).get('fullName', ''),
                      roster_label='当前阵容' if current else '赛季出场球员',
                      roster_note=('当前阵容按球员 ID 关联所选赛季统计。' if current else '根据所选赛季真实出场记录筛选球员。') + '交易球员统计可能包含该赛季其他球队的表现。')
        return result

    def season_players(self, season):
        """Use season statistics, NOT the misleading Core season roster index.

        Core /seasons/Y/teams/T/athletes can return today's roster even for old
        seasons. The statistics collection carries both requestedSeason and each
        athlete's actual season teams. Fetch all pages, then filter those IDs.
        """
        base = WEB + '/statistics/byathlete?'
        def page(number):
            data = self.client.get(base + urlencode({'season': season, 'seasontype': 2, 'isqualified': 'false', 'limit': 200, 'page': number}), 3600)
            if data.get('requestedSeason', {}).get('year') != season:
                raise DataUnavailable('数据源未返回所选赛季，已停止展示以避免错配历史数据。')
            return data
        first = page(1)
        count = first.get('pagination', {}).get('pages', 1)
        if not isinstance(count, int) or not 1 <= count <= 20:
            raise DataUnavailable('赛季统计分页信息无效。')
        pages = [first] + parallel(page, range(2, count + 1))
        players = {}
        for data in pages:
            columns = {c['name']: c.get('names', []) for c in data.get('categories', [])}
            for item in data.get('athletes', []):
                raw = item.get('athlete', {})
                p = self.athlete(raw)
                # The identity object exposes today's age/jersey even for an old
                # statistics collection; don't present them as historical facts.
                p['age'] = None
                p['jersey'] = ''
                cats = [{'stats': [{'name': name, 'value': value} for name, value in zip(columns.get(c['name'], []), c.get('values', []))]}
                        for c in item.get('categories', [])]
                p['stats'] = category_stats(cats)
                p['season_team_ids'] = [str(t['id']) for t in raw.get('teams', [])]
                players[p['id']] = p
        return list(players.values())

    def leaders(self, season, metric):
        raw = self.client.get(f'{CORE}/seasons/{season}/types/2/leaders?limit=10', 1800)
        category = next((c for c in raw.get('categories', []) if c['name'] == LEADER_KEYS[metric]), {})
        def load(item):
            try:
                player = self.season_athlete(item, season)
                # Leader references preserve the team for the selected season.
                ref = item.get('team', {}).get('$ref', '')
                match = re.search(r'/teams/(\d+)', ref)
                player['team_id'] = match.group(1) if match else None
                player['value'] = item.get('value')
                return player
            except DataUnavailable:
                warn('部分榜单信息暂不可用。')
                return None
        return {'season': season, 'metric': metric, 'players': [p for p in parallel(load, category.get('leaders', [])[:10]) if p]}
