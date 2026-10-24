"""Deterministic adapter and transport regressions; no network or browser needed."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from io import BytesIO
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import urlparse, parse_qs

from server.api_client import APIClient, DataUnavailable, trace, warnings
from server.app import create_app, NEW_YORK, BEIJING
from server.provider import ESPNProvider, game_status

FIXTURES = Path(__file__).with_name('fixtures')


def fixture(name):
    return json.loads((FIXTURES / (name + '.json')).read_text(encoding='utf-8'))


class FixtureClient:
    def get(self, url, ttl=0):
        parsed = urlparse(url)
        path, query = parsed.path, parse_qs(parsed.query)
        if path.endswith('/statistics/byathlete'):
            return fixture('season2010' if query.get('season') == ['2010'] else 'season2026')
        if '/search' in path:
            return fixture('search')
        if '/scoreboard' in path:
            return fixture('scores')
        if '/summary' in path:
            return fixture('summary')
        if '/standings' in path:
            return fixture('standings')
        if path.endswith('/statistics/0'):
            return fixture('corestats')
        if path.endswith('/statistics'):
            return fixture('teamstats2010' if query.get('season') == ['2010'] else 'teamstats')
        if path.endswith('/roster'):
            return fixture('roster')
        if path.endswith('/leaders'):
            return fixture('coreleaders')
        if path.endswith('/stats'):
            if '/athletes/110/' in path:
                return fixture('kobe_career')
            if '/athletes/3975/' in path:
                return fixture('curry_career')
            return fixture('playoffs' if query.get('seasontype') == ['3'] else 'career')
        if path.endswith('/overview'):
            if '/athletes/110/' in path:
                return fixture('kobe_overview')
            return fixture('curry_athlete' if '/athletes/3975/' in path else 'athlete')
        if path.endswith('/athletes'):
            return {'items': fixture('coreroster')['items'][:1]}
        if 'sports.core.api' in parsed.netloc and '/athletes/' in path:
            return fixture('coreathlete')
        if '/athletes/' in path:
            if path.endswith('/110'):
                return fixture('kobe_profile')
            return fixture('curry_profile' if path.endswith('/3975') else 'profile')
        if path.endswith('/teams'):
            return fixture('teams')
        if '/teams/' in path:
            return {'team': fixture('roster')['team']}
        raise AssertionError('Unhandled fixture request: ' + url)


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.provider = ESPNProvider(FixtureClient())
        self.app = create_app(self.provider)
        self.client = self.app.test_client()

    def test_all_main_routes(self):
        for path in ['/', '/api/health', '/api/config', '/api/teams', '/api/games/20260317',
                     '/api/game/401810846', '/api/player/search?q=curry', '/api/player/1966',
                     '/api/player/1966?type=playoffs', '/api/team/13?season=2026',
                     '/api/standings?season=2026', '/api/leaders?season=2026']:
            with self.subTest(path=path):
                with self.client.get(path) as response:
                    self.assertEqual(response.status_code, 200)

    def test_invalid_inputs_do_not_reach_provider(self):
        for path in ['/api/games/abcdefgh', '/api/games/20260230', '/api/games/20261301',
                     '/api/games/2026031', '/api/player/abc', '/api/team/LAL',
                     '/api/player/search?q=', '/api/standings?season=banana',
                     '/api/team/13?season=3000', '/api/leaders?metric=xyz',
                     '/api/player/1966?type=wrong']:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 400)

    def test_retired_player_search_works_without_current_search_api(self):
        with patch.object(self.provider.client, 'get', side_effect=AssertionError('Search must use local all-time index')):
            for query in ['科比·布莱恩特', '科比-布莱恩特', '科比布莱恩特', '科比 布莱恩特', 'Kobe Bryant', 'kobe-bryant']:
                with self.subTest(query=query):
                    results = self.provider.search(query)
                    self.assertEqual(results[0]['id'], '110')
                    self.assertEqual(results[0]['name_en'], 'Kobe Bryant')

    def test_partial_search_keeps_retired_players(self):
        self.assertIn('110', [p['id'] for p in self.provider.search('科比')])
        self.assertIn('1035', [p['id'] for p in self.provider.search('Michael Jordan')])
        self.assertIn('3975', [p['id'] for p in self.provider.search('库里')])

    def test_retired_player_career_is_available(self):
        player = self.provider.player('110')
        self.assertEqual(player['name_en'], 'Kobe Bryant')
        self.assertEqual(player['career_totals']['pts'], 33643)
        self.assertEqual(len(player['seasons']), 20)

    def test_date_is_never_shifted_by_age(self):
        with patch.object(self.provider, 'games', return_value={'games': []}) as get:
            for date in ['20100317', '20260317']:
                self.client.get('/api/games/' + date)
                get.assert_called_with(date)

    def test_actual_timezone_daylight_saving(self):
        summer = datetime(2026, 7, 1, 12, tzinfo=BEIJING).astimezone(NEW_YORK)
        winter = datetime(2026, 1, 1, 12, tzinfo=BEIJING).astimezone(NEW_YORK)
        self.assertEqual(summer.hour, 0)
        self.assertEqual(winter.day, 31)
        self.assertEqual(winter.hour, 23)

    def test_boxscore_and_quarters(self):
        game = self.provider.game_detail('401810846')
        self.assertEqual(sum(game['home']['quarters']), game['home']['score'])
        self.assertEqual(sum(game['away']['quarters']), game['away']['score'])
        for group in game['boxscore']:
            actual = sum(p['stats'].get('pts') or 0 for p in group['players'] if not p['dnp'])
            side = next(game[k] for k in ['home', 'away'] if game[k]['id'] == group['team']['id'])
            self.assertEqual(actual, side['score'])

    def test_live_clock_and_period_are_read_from_status(self):
        result = game_status({}, {'status': {'displayClock': '4:23', 'period': 3, 'type': {'state': 'in', 'name': 'STATUS_IN_PROGRESS'}}})
        self.assertEqual((result['period'], result['clock'], result['state']), (3, '4:23', 'in'))

    def test_partial_competition_status_preserves_event_clock(self):
        result = game_status({'status': {'clock': 263, 'period': 3, 'type': {'state': 'in'}}}, {'status': {'type': {'name': 'STATUS_IN_PROGRESS'}}})
        self.assertEqual((result['period'], result['clock'], result['state']), (3, '4:23', 'in'))

    def test_missing_clock_is_not_fabricated_as_zero(self):
        result = game_status({}, {'status': {'period': 4, 'type': {'name': 'STATUS_IN_PROGRESS'}}})
        self.assertEqual(result['clock'], '')
        self.assertEqual(result['state'], 'in')

    def test_zero_clock_does_not_end_a_game_and_fraction_is_preserved(self):
        for clock, expected in [('0.0', '00:00'), ('00', '00:00'), ('0:00', '00:00'), ('0.8', '0.8')]:
            with self.subTest(clock=clock):
                result = game_status({}, {'status': {'displayClock': clock, 'period': 4, 'type': {'state': 'in'}}})
                self.assertEqual(result['clock'], expected)
                self.assertEqual(result['state'], 'in')

    def test_completed_flag_overrides_stale_in_progress_state(self):
        result = game_status({}, {'status': {'displayClock': '0.0', 'period': 4, 'type': {'state': 'in', 'completed': True}}})
        self.assertEqual(result['state'], 'post')

    def test_game_detail_cache_matches_live_poll_interval(self):
        with patch.object(self.provider.client, 'get', wraps=self.provider.client.get) as get:
            self.provider.game_detail('401810846')
        self.assertEqual(get.call_args.args[1], 10)

    def test_career_totals_come_from_source_not_averages(self):
        player = self.provider.player('1966')
        raw = fixture('career')
        totals = next(c for c in raw['categories'] if c['name'] == 'totals')
        self.assertEqual(player['career_totals']['pts'], float(totals['totals'][totals['names'].index('points')]))
        self.assertTrue(any(row['team']['abbr'] == 'CLE' for row in player['seasons']))

    def test_traded_season_does_not_recompute_career(self):
        client = FixtureClient()
        original = client.get
        def duplicate(url, ttl=0):
            data = original(url, ttl)
            if '/stats?' in url:
                for category in data['categories']:
                    category['statistics'] += category['statistics'][:1]
            return data
        with patch.object(client, 'get', side_effect=duplicate):
            altered = ESPNProvider(client).player('1966')
        self.assertEqual(altered['career_totals'], self.provider.player('1966')['career_totals'])
        self.assertEqual(altered['career'], self.provider.player('1966')['career'])

    def test_total_season_rows_keep_their_identity(self):
        client = FixtureClient()
        original = client.get
        def add_total(url, ttl=0):
            data = original(url, ttl)
            if '/stats?' in url:
                data['categories'][0]['statistics'][0]['teamId'] = '0'
            return data
        with patch.object(client, 'get', side_effect=add_total):
            player = ESPNProvider(client).player('1966')
        self.assertEqual(player['seasons'][0]['team']['id'], '0')
        self.assertEqual(player['seasons'][0]['team']['abbr'], 'TOT')

    def test_roster_uses_verified_season_statistics(self):
        with patch.object(self.provider.client, 'get', wraps=self.provider.client.get) as get:
            result = self.provider.team_detail('13', 2026)
        urls = [call.args[0] for call in get.call_args_list]
        self.assertTrue(any('/statistics/byathlete?' in url and 'season=2026' in url for url in urls))
        self.assertFalse(any('/teams/13/athletes' in url for url in urls))
        self.assertGreater(result['stats']['pts'], 90)
        self.assertLess(result['stats']['pts'], 160)
        self.assertLess(result['roster'][0]['stats']['pts'], 60)

    def test_historical_roster_cannot_contain_todays_players(self):
        result = self.provider.team_detail('13', 2010)
        names = [p['name_en'] for p in result['roster']]
        self.assertIn('Kobe Bryant', names)
        self.assertIn('Pau Gasol', names)
        self.assertNotIn('LeBron James', names)
        self.assertNotIn('Luka Doncic', names)
        self.assertAlmostEqual(result['stats']['pts'], 101.69512, places=3)
        kobe = next(p for p in result['roster'] if p['name_en'] == 'Kobe Bryant')
        self.assertAlmostEqual(kobe['stats']['pts'], 26.986301, places=3)

    def test_wrong_season_response_is_rejected(self):
        with self.assertRaises(DataUnavailable):
            self.provider.season_players(2011)

    def test_all_season_stat_pages_are_consumed(self):
        original = self.provider.client.get
        def paginated(url, ttl=0):
            data = original(url, ttl)
            if '/statistics/byathlete' in url:
                data['pagination']['pages'] = 2
                page = int(parse_qs(urlparse(url).query)['page'][0])
                data['athletes'] = data['athletes'][::2] if page == 1 else data['athletes'][1::2]
            return data
        with patch.object(self.provider.client, 'get', side_effect=paginated):
            players = self.provider.season_players(2026)
        self.assertEqual(len(players), len(fixture('season2026')['athletes']))

    def test_provider_failure_is_explicit(self):
        with patch.object(self.provider, 'games', side_effect=DataUnavailable('upstream offline')):
            response = self.client.get('/api/games/20260317')
        self.assertEqual(response.status_code, 502)
        self.assertTrue(response.json['retryable'])
        self.assertNotIn('data', response.json)


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.client = APIClient(Path(self.temp.name) / 'cache.sqlite3')
        trace.set([])
        warnings.set([])

    def tearDown(self):
        self.temp.cleanup()

    def test_one_fetch_for_concurrent_identical_requests(self):
        def response(*args, **kwargs):
            time.sleep(.02)
            return BytesIO(b'{"ok":true}')
        with patch('server.api_client.urlopen', side_effect=response) as request:
            with ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(lambda _: self.client.get('https://site.api.espn.com/test'), range(8)))
        self.assertEqual(request.call_count, 1)
        self.assertTrue(all(r['ok'] for r in results))

    def test_stale_fallback_is_labeled(self):
        url = 'https://site.api.espn.com/test'
        with patch('server.api_client.urlopen', return_value=BytesIO(b'{"ok":true}')):
            self.client.get(url)
        with patch('server.api_client.urlopen', side_effect=URLError('offline')):
            result = self.client.get(url, ttl=0)
        self.assertTrue(result['ok'])
        self.assertTrue(trace.get()[-1]['stale'])
        self.assertTrue(warnings.get())

    def test_uncached_failure_does_not_invent_data(self):
        with patch('server.api_client.urlopen', side_effect=URLError('offline')):
            with self.assertRaises(DataUnavailable):
                self.client.get('https://site.api.espn.com/uncached')

    def test_corrupt_cache_is_not_served_as_stale(self):
        url = 'https://site.api.espn.com/test'
        with patch('server.api_client.urlopen', return_value=BytesIO(b'{"ok":true}')):
            self.client.get(url)
        with self.client.connect() as db:
            db.execute('UPDATE cache SET body=?', ('invalid JSON',))
        with patch('server.api_client.urlopen', side_effect=URLError('offline')):
            with self.assertRaises(DataUnavailable):
                self.client.get(url)

    def test_resource_references_are_restricted(self):
        for url in ['https://example.com/test', 'https://site.api.espn.com:8443/test', 'file:///etc/passwd']:
            with self.subTest(url=url), self.assertRaises(DataUnavailable):
                self.client.get(url)


if __name__ == '__main__':
    unittest.main()
