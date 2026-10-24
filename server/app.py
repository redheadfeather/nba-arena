"""NBA Arena: JSON API application. Run with python -m server.app."""
from datetime import datetime, timezone
import logging
import os
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from flask import Flask, jsonify, request, send_from_directory
from server.api_client import APIClient, DataUnavailable, trace, warnings
from server.provider import ESPNProvider, LEADER_KEYS

ROOT = Path(__file__).resolve().parents[1]
NEW_YORK = ZoneInfo('America/New_York')
BEIJING = ZoneInfo('Asia/Shanghai')
logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s %(message)s')


def current_season():
    now = datetime.now(NEW_YORK)
    return now.year + (1 if now.month >= 10 else 0)


def create_app(provider=None):
    app = Flask(__name__, static_folder=None)
    source = provider or ESPNProvider(APIClient(os.environ.get('NBA_CACHE_PATH', str(ROOT / 'data' / 'api_cache.sqlite3'))))

    @app.before_request
    def begin():
        trace.set([])
        warnings.set([])

    def reply(data):
        items = trace.get()
        fetched = min((i['fetched'] for i in items), default=datetime.now(timezone.utc).timestamp())
        return jsonify(data=data, meta={
            'source': 'ESPN JSON API', 'updated_at': datetime.fromtimestamp(fetched, timezone.utc).isoformat(),
            'cached': bool(items) and all(i['cached'] for i in items), 'stale': any(i['stale'] for i in items),
            'warnings': list(dict.fromkeys(warnings.get())), 'date_convention': 'America/New_York',
        })

    def season():
        value = request.args.get('season', str(current_season()))
        if not re.fullmatch(r'\d{4}', value) or not 1947 <= int(value) <= current_season():
            raise ValueError('赛季年份无效。请使用赛季结束年份，例如 2025-26 为 2026。')
        return int(value)

    def identifier(value):
        if not re.fullmatch(r'[0-9]{1,12}', value):
            raise ValueError('无效的数据 ID。')
        return value

    @app.get('/')
    def index():
        return send_from_directory(ROOT / 'web', 'index.html')

    @app.get('/<any(css,js):folder>/<path:filename>')
    def asset(folder, filename):
        return send_from_directory(ROOT / 'web' / folder, filename)

    @app.get('/api/config')
    def config():
        return reply({'season': current_season(), 'date': datetime.now(NEW_YORK).strftime('%Y%m%d'),
                      'beijing_date': datetime.now(BEIJING).strftime('%Y-%m-%d'),
                      'features': ['games', 'boxscore', 'players', 'comparison', 'standings', 'teams', 'leaders', 'favorites']})

    @app.get('/api/health')
    def health():
        return jsonify(status='ok', version='2.0.0', provider='ESPN JSON API', browser_required=False)

    @app.get('/api/games/<date>')
    def games(date):
        if not re.fullmatch(r'\d{8}', date):
            raise ValueError('日期格式应为 YYYYMMDD。')
        try:
            datetime.strptime(date, '%Y%m%d')
        except ValueError:
            raise ValueError('请输入有效日期。') from None
        return reply(source.games(date))

    @app.get('/api/game/<game_id>')
    def game_detail(game_id):
        return reply(source.game_detail(identifier(game_id)))

    @app.get('/api/live')
    def live():
        return reply(source.games(datetime.now(NEW_YORK).strftime('%Y%m%d')))

    @app.get('/api/teams')
    def teams():
        return reply(source.teams())

    @app.get('/api/standings')
    def standings():
        return reply(source.standings(season()))

    @app.get('/api/team/<team_id>')
    def team_detail(team_id):
        return reply(source.team_detail(identifier(team_id), season()))

    @app.get('/api/player/search')
    def search():
        query = request.args.get('q', '').strip()
        if not 1 <= len(query) <= 80:
            raise ValueError('请输入 1 至 80 个字符搜索球员。')
        return reply(source.search(query))

    @app.get('/api/player/<player_id>')
    def player(player_id):
        kind = request.args.get('type', 'regular')
        if kind not in ('regular', 'playoffs'):
            raise ValueError('不支持的比赛类型。')
        return reply(source.player(identifier(player_id), kind))

    @app.get('/api/leaders')
    def leaders():
        metric = request.args.get('metric', 'pts')
        if metric not in LEADER_KEYS:
            raise ValueError('不支持的榜单类型。')
        return reply(source.leaders(season(), metric))

    @app.errorhandler(ValueError)
    def invalid(exc):
        return jsonify(error=str(exc)), 400

    @app.errorhandler(DataUnavailable)
    def unavailable(exc):
        return jsonify(error=str(exc), retryable=True), 502

    @app.errorhandler(404)
    def missing(exc):
        return jsonify(error='没有找到这个页面或接口。'), 404

    @app.errorhandler(500)
    def failure(exc):
        return jsonify(error='服务处理数据时出错，请稍后重试。'), 500

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        if request.path.startswith('/api/'):
            response.headers['Cache-Control'] = 'no-store'
        return response

    return app


app = create_app()

if __name__ == '__main__':
    app.run(host=os.environ.get('HOST', '127.0.0.1'), port=int(os.environ.get('PORT', 5001)), debug=False)
