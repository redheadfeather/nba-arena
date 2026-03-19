"""
NBA Data API Server - Flask backend for the NBA scoreboard frontend.
Usage: python server/app.py
Then open http://localhost:5000 in your browser.
"""
from flask import Flask, request, jsonify, send_from_directory
import subprocess
import json
import os
import threading
import urllib.request
import sys
import hashlib

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')

# Add server/ dir to sys.path so "from scraper.xxx" style imports work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Add scraper directory for player_stats and other scraper modules
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scraper'))

scrape_lock = threading.Lock()

# In-memory LRU cache for player data (process-level, survives disk cache)
# Key: player name (lowercase), Value: (data, timestamp)
_player_cache = {}
_PLAYER_CACHE_MAX = 100
_PLAYER_CACHE_TTL = 3600  # 1 hour in-memory TTL

import time as _time

def _get_cached_player(name):
    """Get player data from in-memory cache if fresh."""
    key = name.lower().strip()
    if key in _player_cache:
        data, timestamp = _player_cache[key]
        if _time.time() - timestamp < _PLAYER_CACHE_TTL:
            return data
        else:
            del _player_cache[key]
    return None

def _set_cached_player(name, data):
    """Store player data in in-memory cache."""
    key = name.lower().strip()
    if len(_player_cache) >= _PLAYER_CACHE_MAX:
        # Remove oldest entry (simple FIFO for now)
        oldest_key = next(iter(_player_cache))
        del _player_cache[oldest_key]
    _player_cache[key] = (data, _time.time())

# === ASYNC SCRAPE JOB MANAGEMENT ===

import uuid
import queue
import time as _time

# Job states
JOB_QUEUED = 'queued'
JOB_SCRAPING = 'scraping'
JOB_COMPLETED = 'completed'
JOB_FAILED = 'failed'

# In-memory job store: job_id -> job_data
_jobs = {}
_jobs_lock = threading.Lock()

# Thread-safe job queue
_job_queue = queue.Queue()

# Maximum concurrent scraping threads
_MAX_SCRAPING_THREADS = 2
_active_scrape_count = 0
_active_lock = threading.Lock()

def _create_job(player_name, force_refresh=False):
    """Create a new async scrape job."""
    job_id = str(uuid.uuid4())[:8]
    job = {
        'id': job_id,
        'player_name': player_name,
        'status': JOB_QUEUED,
        'result': None,
        'error': None,
        'created_at': _time.time(),
        'started_at': None,
        'completed_at': None,
        'force_refresh': force_refresh,
        'progress': 0,
        'stage': 'queued',
        'stage_message': '等待中...',
    }
    with _jobs_lock:
        _jobs[job_id] = job
    return job

def _update_job(job_id, status=None, result=None, error=None, progress=None, stage=None, stage_message=None):
    """Update job status."""
    with _jobs_lock:
        if job_id in _jobs:
            job = _jobs[job_id]
            if status:
                job['status'] = status
            if result is not None:
                job['result'] = result
            if error is not None:
                job['error'] = error
            if progress is not None:
                job['progress'] = progress
            if stage is not None:
                job['stage'] = stage
            if stage_message is not None:
                job['stage_message'] = stage_message
            if status == JOB_SCRAPING and job['started_at'] is None:
                job['started_at'] = _time.time()
            if status in (JOB_COMPLETED, JOB_FAILED):
                job['completed_at'] = _time.time()

def _get_job(job_id):
    """Get job by ID."""
    with _jobs_lock:
        return _jobs.get(job_id)

def _get_all_jobs():
    """Get all jobs, sorted by creation time (newest first)."""
    with _jobs_lock:
        jobs = list(_jobs.values())
    return sorted(jobs, key=lambda x: x['created_at'], reverse=True)

def _cleanup_old_jobs(max_age_seconds=3600):
    """Remove jobs older than max_age_seconds."""
    now = _time.time()
    with _jobs_lock:
        to_remove = [jid for jid, job in _jobs.items()
                     if now - job['created_at'] > max_age_seconds]
        for jid in to_remove:
            del _jobs[jid]

def _scrape_worker():
    """Worker thread that processes the job queue."""
    global _active_scrape_count
    while True:
        try:
            job_id, player_name, force_refresh = _job_queue.get(timeout=1)
        except queue.Empty:
            continue

        # Acquire lock for concurrent scraping limit
        with _active_lock:
            if _active_scrape_count >= _MAX_SCRAPING_THREADS:
                # Put back in queue, wait
                _job_queue.put((job_id, player_name, force_refresh))
                _time.sleep(0.5)
                continue
            _active_scrape_count += 1

        # Create progress callback for this job
        def progress_callback(stage, progress, message):
            _update_job(job_id, status=JOB_SCRAPING, stage=stage, progress=progress, stage_message=message)

        try:
            _update_job(job_id, status=JOB_SCRAPING, stage='launching', progress=5, stage_message='启动抓取任务...')

            # Import and call scrape_player
            from player_stats import scrape_player

            # Perform the actual scrape with progress callback
            data, error, from_cache = scrape_player(player_name, force_refresh=force_refresh, progress_callback=progress_callback)

            if error:
                _update_job(job_id, status=JOB_FAILED, error=error, stage='error', stage_message='抓取失败')
            elif data is None:
                # Scrape returned None - page didn't load correctly (e.g., URL validation failed)
                _update_job(job_id, status=JOB_FAILED, error='页面加载失败，请稍后重试', stage='error', stage_message='页面加载失败')
            else:
                # Store in memory cache
                _set_cached_player(player_name, data)
                _update_job(job_id, status=JOB_COMPLETED, result=data, progress=100, stage='completed', stage_message='抓取完成')

        except Exception as e:
            _update_job(job_id, status=JOB_FAILED, error=str(e), stage='error', stage_message='抓取出错')
        finally:
            with _active_lock:
                _active_scrape_count -= 1
            _job_queue.task_done()

# Start worker threads
for i in range(3):
    t = threading.Thread(target=_scrape_worker, daemon=True)
    t.start()

# Periodic cleanup of old jobs (every 10 minutes)
def _periodic_cleanup():
    while True:
        _time.sleep(600)
        _cleanup_old_jobs()

cleanup_thread = threading.Thread(target=_periodic_cleanup, daemon=True)
cleanup_thread.start()

# Cache for player names dict (loaded from disk)
_names_cache = None
_names_cache_time = 0
_NAMES_CACHE_TTL = 3600  # 1 hour

def _get_names_dict():
    """Get player names dict with caching."""
    global _names_cache, _names_cache_time
    if _names_cache is not None and _time.time() - _names_cache_time < _NAMES_CACHE_TTL:
        return _names_cache
    import re
    dict_path = os.path.join(DATA_DIR, 'player_names_cn.py')
    _names_cache = {}
    if os.path.exists(dict_path):
        with open(dict_path, 'r', encoding='utf-8') as f:
            content = f.read()
        for line in content.split('\n'):
            line = line.strip()
            if ':' in line:
                match = re.match(r'''\s*['"]([^'"]+)['"]:\s*['"]([^'"]+)['"]''', line)
                if match:
                    _names_cache[match.group(1)] = match.group(2)
    _names_cache_time = _time.time()
    return _names_cache

# Add data directory to path for player name translation
sys.path.insert(0, DATA_DIR)
try:
    from player_names_cn import PLAYER_NAMES_CN
except:
    PLAYER_NAMES_CN = {}

def translate_name(name):
    """Translate English player name to Chinese."""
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


def scrape_date(date_str):
    scrape_script = os.path.join(BASE_DIR, 'scripts', 'nba_daily_scrape.py')
    # Use 120s timeout for historical dates (may have 10+ games)
    result = subprocess.run(
        ['python', scrape_script, date_str],
        capture_output=True, text=True, timeout=120
    )
    # Check if scraping actually produced data, not just exit code 0
    has_data = False
    if result.returncode == 0:
        json_path = os.path.join(DATA_DIR, f'nba_{date_str}_complete.json')
        if os.path.exists(json_path):
            file_size = os.path.getsize(json_path)
            has_data = file_size > 1000  # Reject tiny/empty files
    return has_data, result.stdout, result.stderr

def load_game_data(date_str):
    json_path = os.path.join(DATA_DIR, f'nba_{date_str}_complete.json')
    if os.path.exists(json_path):
        # Check file size to avoid reading empty/broken files
        if os.path.getsize(json_path) < 100:
            return None
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Return None if data is empty
            return data if data and len(data) > 0 else None
    return None

@app.route('/')
def index():
    return send_from_directory(os.path.join(BASE_DIR, 'web'), 'index.html')

@app.route('/css/<path:filename>')
def serve_css(filename):
    return send_from_directory(os.path.join(BASE_DIR, 'web', 'css'), filename)

@app.route('/js/<path:filename>')
def serve_js(filename):
    return send_from_directory(os.path.join(BASE_DIR, 'web', 'js'), filename)

@app.route('/api/check/<date>')
def check_date(date):
    json_path = os.path.join(DATA_DIR, f'nba_{date}_complete.json')
    md_path = os.path.join(OUTPUT_DIR, f'nba_{date}.md')
    return jsonify({
        'has_json': os.path.exists(json_path),
        'has_md': os.path.exists(md_path)
    })

# === PLAYER STATS API ===

@app.route('/api/player/<path:name>')
def get_player(name):
    """Fetch player career stats."""
    from player_stats import scrape_player

    player_name = name.strip()
    if not player_name or len(player_name) < 3:
        return jsonify({'error': 'Player name too short'}), 400

    # Check if force refresh is requested
    force_refresh = request.args.get('refresh', '').lower() in ('1', 'true', 'yes')

    # Check in-memory cache first (fast) - unless force refresh
    if not force_refresh:
        cached = _get_cached_player(player_name)
        if cached is not None:
            return jsonify({'data': cached, 'cached': True})

    # Try to fetch fresh data
    data, error, from_cache = scrape_player(player_name, force_refresh=force_refresh)

    # If rate limited error, try to return stale disk cache
    if error and 'rate limited' in error.lower():
        # Try disk cache even if stale
        cache_key = hashlib.md5(player_name.encode()).hexdigest()
        cache_file = os.path.join(DATA_DIR, 'player_cache', f"{cache_key}.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    stale_data = json.load(f)
                return jsonify({
                    'data': stale_data,
                    'cached': True,
                    'stale': True,
                    'error': '数据来自缓存（BBR限流中），可能不是最新数据'
                })
            except:
                pass
        return jsonify({'error': error}), 429

    if error:
        return jsonify({'error': error}), 404

    # If data is None (e.g., URL validation failed), return error
    if data is None:
        return jsonify({'error': '页面加载失败，请稍后重试'}), 500

    # Store in memory cache for next request (only if not from disk cache, to avoid overwriting with older data)
    if not from_cache:
        _set_cached_player(player_name, data)

    return jsonify({'data': data, 'cached': from_cache, 'refreshed': force_refresh})

# === ASYNC SCRAPE API ===

@app.route('/api/player/async/<path:name>')
def async_scrape_player(name):
    """Trigger async scrape for a player. Returns job_id immediately."""
    player_name = name.strip()
    if not player_name or len(player_name) < 3:
        return jsonify({'error': 'Player name too short'}), 400

    force_refresh = request.args.get('refresh', '').lower() in ('1', 'true', 'yes')

    # Check in-memory cache first
    if not force_refresh:
        cached = _get_cached_player(player_name)
        if cached is not None:
            return jsonify({
                'job_id': None,
                'status': 'cached',
                'data': cached,
                'message': 'Data found in cache'
            })

    # Check if this player already has an active job
    with _jobs_lock:
        for job in _jobs.values():
            if job['player_name'].lower() == player_name.lower() and job['status'] in (JOB_QUEUED, JOB_SCRAPING):
                return jsonify({
                    'job_id': job['id'],
                    'status': job['status'],
                    'message': 'Scrape already in progress'
                })

    # Create new job
    job = _create_job(player_name, force_refresh)
    _job_queue.put((job['id'], player_name, force_refresh))

    return jsonify({
        'job_id': job['id'],
        'status': JOB_QUEUED,
        'message': 'Scrape job queued'
    })

@app.route('/api/player/jobs')
def get_all_jobs():
    """Get all async scrape jobs."""
    jobs = _get_all_jobs()
    # Return simplified job info (no result data to reduce payload)
    simplified = []
    now = _time.time()
    for job in jobs[:20]:  # Limit to 20 most recent
        # Calculate estimated remaining time
        estimated_remaining = None
        if job['status'] == JOB_SCRAPING and job['started_at']:
            elapsed = now - job['started_at']
            if job['progress'] > 5:
                total_estimated = elapsed / (job['progress'] / 100)
                estimated_remaining = max(1, int(total_estimated - elapsed))

        simplified.append({
            'id': job['id'],
            'player_name': job['player_name'],
            'status': job['status'],
            'progress': job['progress'],
            'stage': job.get('stage', ''),
            'stage_message': job.get('stage_message', ''),
            'created_at': job['created_at'],
            'started_at': job['started_at'],
            'completed_at': job['completed_at'],
            'error': job['error'] if job['status'] == JOB_FAILED else None,
            'estimated_remaining': estimated_remaining,
        })
    return jsonify({'jobs': simplified})

@app.route('/api/player/job/<job_id>')
def get_job_status(job_id):
    """Get status of a specific scrape job."""
    job = _get_job(job_id)
    if not job:
        return jsonify({'error': 'Job not found'}), 404

    # Calculate estimated remaining time based on progress
    estimated_remaining = None
    if job['status'] == JOB_SCRAPING and job['started_at']:
        elapsed = _time.time() - job['started_at']
        if job['progress'] > 5:
            total_estimated = elapsed / (job['progress'] / 100)
            estimated_remaining = max(1, int(total_estimated - elapsed))

    result = {
        'id': job['id'],
        'player_name': job['player_name'],
        'status': job['status'],
        'progress': job['progress'],
        'stage': job.get('stage', ''),
        'stage_message': job.get('stage_message', ''),
        'created_at': job['created_at'],
        'started_at': job['started_at'],
        'completed_at': job['completed_at'],
        'error': job['error'],
        'estimated_remaining': estimated_remaining,
    }

    # Include result if completed
    if job['status'] == JOB_COMPLETED and job['result']:
        result['data'] = job['result']

    return jsonify(result)

@app.route('/api/player/search')
def search_players():
    """Search players by name - returns list of matching player names."""
    query = request.args.get('q', '').strip().lower()
    if not query or len(query) < 2:
        return jsonify({'results': []})

    # Load translation dict for searching (cached)
    names_cn = _get_names_dict()

    # Search in both English and Chinese names
    results = []
    seen = set()

    for en_name, cn_name in names_cn.items():
        en_lower = en_name.lower()
        cn_lower = cn_name.lower()

        # Check if query matches
        if (query in en_lower) or (query in cn_lower):
            if en_name not in seen:
                results.append({'en': en_name, 'cn': cn_name})
                seen.add(en_name)

    # Sort: exact match first, then starts-with, then contains
    def sort_key(x):
        en = x['en'].lower()
        if en == query:
            return (0, en)
        elif en.startswith(query):
            return (1, en)
        else:
            return (2, en)

    results.sort(key=sort_key)
    return jsonify({'results': results[:20]})

# === TEAM API ===

TEAMS_LIST = [
    {'abbr': 'ATL', 'name_en': 'Atlanta Hawks', 'name_cn': '老鹰', 'espn_id': 'ATL'},
    {'abbr': 'BOS', 'name_en': 'Boston Celtics', 'name_cn': '凯尔特人', 'espn_id': 'BOS'},
    {'abbr': 'BRK', 'name_en': 'Brooklyn Nets', 'name_cn': '篮网', 'espn_id': 'BKN'},
    {'abbr': 'CHO', 'name_en': 'Charlotte Hornets', 'name_cn': '黄蜂', 'espn_id': 'CHO'},
    {'abbr': 'CHI', 'name_en': 'Chicago Bulls', 'name_cn': '公牛', 'espn_id': 'CHI'},
    {'abbr': 'CLE', 'name_en': 'Cleveland Cavaliers', 'name_cn': '骑士', 'espn_id': 'CLE'},
    {'abbr': 'DAL', 'name_en': 'Dallas Mavericks', 'name_cn': '独行侠', 'espn_id': 'DAL'},
    {'abbr': 'DEN', 'name_en': 'Denver Nuggets', 'name_cn': '掘金', 'espn_id': 'DEN'},
    {'abbr': 'DET', 'name_en': 'Detroit Pistons', 'name_cn': '活塞', 'espn_id': 'DET'},
    {'abbr': 'GSW', 'name_en': 'Golden State Warriors', 'name_cn': '勇士', 'espn_id': 'GSW'},
    {'abbr': 'HOU', 'name_en': 'Houston Rockets', 'name_cn': '火箭', 'espn_id': 'HOU'},
    {'abbr': 'IND', 'name_en': 'Indiana Pacers', 'name_cn': '步行者', 'espn_id': 'IND'},
    {'abbr': 'LAC', 'name_en': 'Los Angeles Clippers', 'name_cn': '快船', 'espn_id': 'LAC'},
    {'abbr': 'LAL', 'name_en': 'Los Angeles Lakers', 'name_cn': '湖人', 'espn_id': 'LAL'},
    {'abbr': 'MEM', 'name_en': 'Memphis Grizzlies', 'name_cn': '灰熊', 'espn_id': 'MEM'},
    {'abbr': 'MIA', 'name_en': 'Miami Heat', 'name_cn': '热火', 'espn_id': 'MIA'},
    {'abbr': 'MIL', 'name_en': 'Milwaukee Bucks', 'name_cn': '雄鹿', 'espn_id': 'MIL'},
    {'abbr': 'MIN', 'name_en': 'Minnesota Timberwolves', 'name_cn': '森林狼', 'espn_id': 'MIN'},
    {'abbr': 'NOP', 'name_en': 'New Orleans Pelicans', 'name_cn': '鹈鹕', 'espn_id': 'NOP'},
    {'abbr': 'NYK', 'name_en': 'New York Knicks', 'name_cn': '尼克斯', 'espn_id': 'NYK'},
    {'abbr': 'OKC', 'name_en': 'Oklahoma City Thunder', 'name_cn': '雷霆', 'espn_id': 'OKC'},
    {'abbr': 'ORL', 'name_en': 'Orlando Magic', 'name_cn': '魔术', 'espn_id': 'ORL'},
    {'abbr': 'PHI', 'name_en': 'Philadelphia 76ers', 'name_cn': '76人', 'espn_id': 'PHI'},
    {'abbr': 'PHO', 'name_en': 'Phoenix Suns', 'name_cn': '太阳', 'espn_id': 'PHO'},
    {'abbr': 'POR', 'name_en': 'Portland Trail Blazers', 'name_cn': '开拓者', 'espn_id': 'POR'},
    {'abbr': 'SAC', 'name_en': 'Sacramento Kings', 'name_cn': '国王', 'espn_id': 'SAC'},
    {'abbr': 'SAS', 'name_en': 'San Antonio Spurs', 'name_cn': '马刺', 'espn_id': 'SAS'},
    {'abbr': 'TOR', 'name_en': 'Toronto Raptors', 'name_cn': '猛龙', 'espn_id': 'TOR'},
    {'abbr': 'UTA', 'name_en': 'Utah Jazz', 'name_cn': '爵士', 'espn_id': 'UTA'},
    {'abbr': 'WAS', 'name_en': 'Washington Wizards', 'name_cn': '奇才', 'espn_id': 'WAS'},
]

def get_current_nba_season():
    """Get current NBA season year (e.g. 2026 for 2025-26 season)."""
    from datetime import datetime
    now = datetime.now()
    # NBA season runs Oct-Jun. If before July, season is same year; else next year.
    if now.month >= 7:
        return now.year + 1
    return now.year

@app.route('/api/teams')
def get_teams():
    """Get list of all NBA teams."""
    return jsonify({'teams': TEAMS_LIST})

@app.route('/api/team/<abbr>')
def get_team(abbr):
    """Get basic team info."""
    abbr = abbr.upper()
    for t in TEAMS_LIST:
        if t['abbr'] == abbr:
            return jsonify(t)
    return jsonify({'error': 'Team not found'}), 404

@app.route('/api/standings')
def get_standings():
    """Get current NBA standings from ESPN API."""
    url = 'https://site.api.espn.com/apis/v2/sports/basketball/nba/standings'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

    conferences = []
    for conf in data.get('children', []):
        conf_name = conf.get('name', '')
        is_east = 'east' in conf_name.lower()
        entries = conf.get('standings', {}).get('entries', [])

        teams = []
        for entry in entries:
            team = entry.get('team', {})
            stats = {s['name']: s.get('displayValue', '') for s in entry.get('stats', [])}

            teams.append({
                'abbr': team.get('abbreviation', ''),
                'name_en': team.get('displayName', ''),
                'location': team.get('location', ''),
                'name': team.get('name', ''),
                'logo': next((l['href'] for l in team.get('logos', []) if 'scoreboard' in l.get('rel', [])), team.get('logos', [{}])[0].get('href', '')),
                'wins': stats.get('wins', ''),
                'losses': stats.get('losses', ''),
                'gb': stats.get('gamesBehind', ''),
                'streak': stats.get('streak', ''),
                'pct': stats.get('winPercent', ''),
                'pts_per_g': stats.get('avgPointsFor', ''),
                'opp_pts_per_g': stats.get('avgPointsAgainst', ''),
                'home': stats.get('Home', ''),
                'road': stats.get('Road', ''),
                'division': stats.get('divisionWinPercent', ''),
                'conference': stats.get('vs. Conf.', ''),
                'last10': stats.get('Last Ten Games', ''),
                'playoff_seed': stats.get('playoffSeed', ''),
            })

        conferences.append({
            'name': conf_name,
            'is_east': is_east,
            'teams': teams,
        })

    return jsonify({'conferences': conferences})

def _get_espn_current_roster(abbr):
    """Fetch current roster from ESPN API for a team abbreviation.

    Returns a set of player full names currently on the team, or None on failure.
    """
    espn_id = None
    for t in TEAMS_LIST:
        if t['abbr'] == abbr:
            espn_id = t.get('espn_id', abbr)
            break
    if not espn_id:
        return None
    url = f'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams/{espn_id}/roster'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read())
        athletes = data.get('athletes', [])
        return set(a.get('fullName', '') for a in athletes if a.get('fullName'))
    except Exception:
        return None

@app.route('/api/team/<abbr>/roster')
def get_team_roster(abbr):
    """Get team roster with per-game stats from BBR.

    Query params:
      year: season year (e.g. 2026 for 2025-26 season). Defaults to current NBA season.
      For the current season, filters out traded players using ESPN live roster.
    """
    abbr = abbr.upper()
    year = request.args.get('year', type=int) or get_current_nba_season()

    try:
        from scraper.team_stats import get_team_roster_and_stats
        data, error, _ = get_team_roster_and_stats(abbr, year)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

    if error:
        return jsonify({'error': error}), 404

    # For current season, filter out traded players using ESPN live roster
    if year == get_current_nba_season():
        espn_roster = _get_espn_current_roster(abbr)
        if espn_roster:
            data['roster'] = [p for p in data['roster'] if p['name_en'] in espn_roster]

    # Translate player names to Chinese
    for p in data.get('roster', []):
        p['name_cn'] = translate_name(p['name_en'])

    return jsonify(data)

@app.route('/api/team/<abbr>/stats')
def get_team_stats(abbr):
    """Get team total stats (per-game averages).

    Query params:
      year: season year (e.g. 2026 for 2025-26 season). Defaults to current NBA season.
    """
    abbr = abbr.upper()
    year = request.args.get('year', type=int) or get_current_nba_season()

    from scraper.team_stats import get_team_roster_and_stats
    data, error, _ = get_team_roster_and_stats(abbr, year)

    if error:
        return jsonify({'error': error}), 404

    # Return just totals with mapped field names
    totals = data.get('totals', {})
    mapped = {
        'games': totals.get('games', ''),
        'mp': totals.get('mp_per_g', ''),
        'pts': totals.get('pts_per_g', ''),
        'reb': totals.get('trb_per_g', ''),
        'ast': totals.get('ast_per_g', ''),
        'stl': totals.get('stl_per_g', ''),
        'blk': totals.get('blk_per_g', ''),
        'tov': totals.get('tov_per_g', ''),
        'pf': totals.get('pf_per_g', ''),
        'fg': totals.get('fg_per_g', ''),
        'fga': totals.get('fga_per_g', ''),
        'fg_pct': totals.get('fg_pct', ''),
        '3pt': totals.get('fg3_per_g', ''),
        '3pta': totals.get('fg3a_per_g', ''),
        '3p_pct': totals.get('fg3_pct', ''),
        'ft': totals.get('ft_per_g', ''),
        'fta': totals.get('fta_per_g', ''),
        'ft_pct': totals.get('ft_pct', ''),
        'orb': totals.get('orb_per_g', ''),
        'drb': totals.get('drb_per_g', ''),
        'efg_pct': totals.get('efg_pct', ''),
    }

    return jsonify({
        'team_abbr': abbr,
        'team_name': data.get('team_name', ''),
        'season': data.get('season', ''),
        'stats': mapped,
    })

# === LIVE SCORES API ===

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

def get_live_scores():
    """Fetch live scores from ESPN API."""
    url = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read())
        return data.get('events', [])
    except Exception as e:
        return []

@app.route('/api/live')
def get_live():
    """Get live scores from ESPN API."""
    events = get_live_scores()

    games = []
    for e in events:
        comp = e.get('competitions', [{}])[0]
        status_type = e.get('status', {}).get('type', {})
        status_name = status_type.get('name', 'UNKNOWN')

        home_team = None
        away_team = None
        home_score = ''
        away_score = ''

        for competitor in comp.get('competitors', []):
            team = competitor.get('team', {})
            abbr = team.get('abbreviation', '')
            cn_name, en_name = TEAM_DISPLAY.get(abbr, (abbr, team.get('displayName', abbr)))

            if competitor.get('homeAway') == 'home':
                home_team = {'abbr': abbr, 'cn': cn_name, 'en': en_name or team.get('displayName', abbr)}
                home_score = competitor.get('score', '')
            else:
                away_team = {'abbr': abbr, 'cn': cn_name, 'en': en_name or team.get('displayName', abbr)}
                away_score = competitor.get('score', '')

        period = comp.get('status', {}).get('period', 0)
        clock = comp.get('status', {}).get('displayClock', '')

        game = {
            'id': e.get('id', ''),
            'title': f"{away_team['cn']} @ {home_team['cn']}" if away_team and home_team else e.get('name', 'Unknown'),
            'status': status_name,
            'period': period,
            'clock': clock,
            'home': home_team,
            'away': away_team,
            'home_score': home_score,
            'away_score': away_score,
        }
        games.append(game)

    return jsonify({'games': games, 'source': 'ESPN'})

@app.route('/api/live/players')
def get_live_players():
    """Get live scores with player stats from ESPN boxscore."""
    import sys
    SCRIPTS_DIR = os.path.join(BASE_DIR, 'scripts')
    sys.path.insert(0, SCRIPTS_DIR)
    from scrape_espn_boxscore import get_live_games_with_stats, get_live_game_ids

    # Get live game IDs from ESPN scoreboard
    live_ids = get_live_game_ids()
    if not live_ids:
        return jsonify({'games': [], 'source': 'ESPN'})

    # Scrape player stats for each live game
    games = []
    for game_id in live_ids:
        try:
            data = scrape_espn_boxscore(game_id)
            if data and data.get('players'):
                games.append(data)
        except Exception as e:
            print(f"Error scraping game {game_id}: {e}")

    # If no boxscore data, fall back to basic scores
    if not games:
        events = get_live_scores()
        for e in events:
            comp = e.get('competitions', [{}])[0]
            status_type = e.get('status', {}).get('type', {})
            status_name = status_type.get('name', 'UNKNOWN')
            if status_name != 'STATUS_IN_PROGRESS':
                continue

            home_team = None
            away_team = None
            for competitor in comp.get('competitors', []):
                team = competitor.get('team', {})
                abbr = team.get('abbreviation', '')
                cn_name, en_name = TEAM_DISPLAY.get(abbr, (abbr, team.get('displayName', abbr)))
                if competitor.get('homeAway') == 'home':
                    home_team = {'abbr': abbr, 'cn': cn_name, 'en': en_name or team.get('displayName', abbr)}
                else:
                    away_team = {'abbr': abbr, 'cn': cn_name, 'en': en_name or team.get('displayName', abbr)}

            period = comp.get('status', {}).get('period', 0)
            clock = comp.get('status', {}).get('displayClock', '')

            games.append({
                'game_id': e.get('id', ''),
                'title': f"{away_team['cn']} @ {home_team['cn']}" if away_team and home_team else e.get('name', 'Unknown'),
                'teams': [],
                'players': [],
                'status': status_name,
                'period': period,
                'clock': clock,
                'home': home_team,
                'away': away_team,
                'home_score': '',
                'away_score': '',
            })

    return jsonify({'games': games, 'source': 'ESPN'})

def scrape_espn_boxscore(game_id):
    """Scrape player stats for a game from ESPN."""
    from scrape_espn_boxscore import scrape_espn_boxscore as _scrape
    return _scrape(game_id)

def beijing_to_eastern_date(date_str):
    """Convert Beijing date to US Eastern date.

    Beijing is UTC+8, Eastern is UTC-5 (EST) or UTC-4 (EDT).
    NBA games start at 7pm-10pm ET (8am-11am Beijing next day).

    When user inputs March 19 Beijing, games on March 18 ET would still be
    "today" in their mind since those games end at 11am Beijing March 19.
    """
    from datetime import datetime, timedelta

    try:
        year = int(date_str[:4])
        month = int(date_str[4:6])
        day = int(date_str[6:8])
        # Assume user inputs Beijing time at noon
        beijing_dt = datetime(year, month, day, 12, 0, 0)
    except:
        return date_str

    # Beijing is +8, Eastern is -5 (EST): 13 hour difference
    eastern_dt = beijing_dt - timedelta(hours=13)

    return eastern_dt.strftime('%Y%m%d')

def calculate_game_scores(game):
    """Calculate team scores from player points and add to game object."""
    if 'away_score' in game and game['away_score']:
        return  # Already has scores
    players = game.get('players', [])
    if not players:
        return
    title = game.get('title', '')
    parts = title.split(' at ')
    if len(parts) != 2:
        return
    away_team_name = parts[0].strip()
    home_team_name = parts[1].split(' Box Score')[0].strip()

    TEAM_EN_TO_ABBR = {
        'Atlanta Hawks': 'ATL', 'Cleveland Cavaliers': 'CLE',
        'Boston Celtics': 'BOS', 'Brooklyn Nets': 'BRK',
        'New York Knicks': 'NYK', 'Philadelphia 76ers': 'PHI',
        'Toronto Raptors': 'TOR', 'Chicago Bulls': 'CHI',
        'Detroit Pistons': 'DET', 'Indiana Pacers': 'IND',
        'Milwaukee Bucks': 'MIL', 'Charlotte Hornets': 'CHO',
        'Miami Heat': 'MIA', 'Orlando Magic': 'ORL',
        'Washington Wizards': 'WAS', 'Denver Nuggets': 'DEN',
        'Minnesota Timberwolves': 'MIN', 'Portland Trail Blazers': 'POR',
        'Oklahoma City Thunder': 'OKC', 'Utah Jazz': 'UTA',
        'Golden State Warriors': 'GSW', 'Los Angeles Clippers': 'LAC',
        'Los Angeles Lakers': 'LAL', 'Phoenix Suns': 'PHO',
        'Sacramento Kings': 'SAC', 'Dallas Mavericks': 'DAL',
        'Houston Rockets': 'HOU', 'Memphis Grizzlies': 'MEM',
        'New Orleans Pelicans': 'NOP', 'San Antonio Spurs': 'SAS',
        'Charlotte Bobcats': 'CHA',
        # Historical team names
        'New Orleans Hornets': 'NOH',
        'New Jersey Nets': 'NJN',
        'Seattle SuperSonics': 'SEA',
        'Vancouver Grizzlies': 'VAN',
        'Washington Bullets': 'WSB',
        'New Orleans Hornets': 'NOH',
    }

    away_abbr = TEAM_EN_TO_ABBR.get(away_team_name, '')
    home_abbr = TEAM_EN_TO_ABBR.get(home_team_name, '')

    if away_abbr and home_abbr:
        away_pts = sum(int(p.get('pts', 0) or 0) for p in players if p.get('team_abbr') == away_abbr)
        home_pts = sum(int(p.get('pts', 0) or 0) for p in players if p.get('team_abbr') == home_abbr)
        game['away_score'] = str(away_pts)
        game['home_score'] = str(home_pts)


def calculate_all_scores(data):
    """Calculate scores for all games in data list."""
    for game in data:
        calculate_game_scores(game)


@app.route('/api/games/<date>')
def get_games(date):
    if len(date) != 8:
        return jsonify({'error': 'Invalid date format. Use YYYYMMDD.'}), 400

    # Check if this is a recent date (within last 2 years) - only then apply timezone conversion
    # For historical dates, use the date as-is
    from datetime import datetime, timedelta
    try:
        req_year = int(date[:4])
        req_month = int(date[4:6])
        req_day = int(date[6:8])
        req_dt = datetime(req_year, req_month, req_day)
        today_dt = datetime.now()
        days_diff = (today_dt - req_dt).days
        is_recent = days_diff <= 730  # Within ~2 years
    except:
        is_recent = True  # Default to applying conversion if date parsing fails

    # Convert Beijing date to US Eastern date only for recent dates
    if is_recent:
        eastern_date = beijing_to_eastern_date(date)
        beijing_note = ''
        if eastern_date != date:
            beijing_note = f'北京时间{date} = 美国东部{eastern_date}'
    else:
        # For historical dates, don't convert - use as-is
        eastern_date = date
        beijing_note = ''

    # Check if there are live games now
    if date == get_today_str():
        live = get_live_scores()
        if any(e.get('status',{}).get('type',{}).get('name') == 'STATUS_IN_PROGRESS' for e in live):
            return jsonify({
                'data': [],
                'has_live': True,
                'message': 'Live games in progress. Use /api/live for live scores.',
                'note': beijing_note
            })

    # Try BBR cache first (fast)
    data = load_game_data(eastern_date)
    if data is not None and len(data) > 0:
        calculate_all_scores(data)
        result = {'data': data, 'cached': True}
        if beijing_note:
            result['note'] = beijing_note
        return jsonify(result)

    # No cache - determine what sources to try based on date
    from datetime import datetime, timedelta
    try:
        req_year = int(eastern_date[:4])
        req_month = int(eastern_date[4:6])
        req_day = int(eastern_date[6:8])
        req_dt = datetime(req_year, req_month, req_day)
        today_dt = datetime.now()
        days_diff = (today_dt - req_dt).days
    except:
        days_diff = 999  # Default to very old if parsing fails

    # Try BBR scrape for dates at least 2 days ago (with 120s timeout)
    # Skip BBR for very recent dates (0-1 days) as it usually doesn't have data yet
    if days_diff >= 2:
        with scrape_lock:
            success, stdout, stderr = scrape_date(eastern_date)
            if success:
                data = load_game_data(eastern_date)
                if data is not None and len(data) > 0:
                    calculate_all_scores(data)
                    result = {'data': data, 'cached': False, 'source': 'BBR'}
                    if beijing_note:
                        result['note'] = beijing_note
                    return jsonify(result)

    # Try Hupu for very recent dates (last 3 days) - has complete player stats
    if 0 <= days_diff <= 3:
        hupu_games = get_hupu_games_for_date(eastern_date)
        if hupu_games:
            result = {'data': hupu_games, 'cached': False, 'source': 'Hupu'}
            if beijing_note:
                result['note'] = beijing_note
            return jsonify(result)

    # Try ESPN (only has current day's data)
    espn_games = get_espn_games_for_date(eastern_date)
    if espn_games:
        result = {'data': espn_games, 'cached': False, 'source': 'ESPN'}
        if beijing_note:
            result['note'] = beijing_note
        return jsonify(result)

    # No data found from any source
    return jsonify({
        'error': 'No games found for this date.',
        'note': beijing_note if beijing_note else None
    }), 404

def get_espn_games_for_date(eastern_date):
    """Get games from ESPN for a specific US Eastern date.

    ESPN stores games by their US Eastern date.
    Returns list of game dicts with basic info and top performers from ESPN.
    """
    import urllib.request
    import json

    try:
        url = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard'
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read())
    except:
        return None

    events = data.get('events', [])
    games = []

    for e in events:
        date_str = e.get('date', '')
        if not date_str:
            continue

        # Parse ESPN's UTC date
        from datetime import datetime, timedelta
        dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        ny_dt = dt + timedelta(hours=-5)  # UTC to Eastern

        # Check if this game is on the requested date
        game_date_str = ny_dt.strftime('%Y%m%d')
        if game_date_str != eastern_date:
            continue

        comp = e.get('competitions', [{}])[0]
        status_type = e.get('status', {}).get('type', {})
        status_name = status_type.get('name', 'UNKNOWN')

        home_team = None
        away_team = None
        home_score = ''
        away_score = ''

        for competitor in comp.get('competitors', []):
            team = competitor.get('team', {})
            abbr = team.get('abbreviation', '')
            cn_name, en_name = TEAM_DISPLAY.get(abbr, (abbr, team.get('displayName', abbr)))

            if competitor.get('homeAway') == 'home':
                home_team = {'abbr': abbr, 'cn': cn_name, 'en': en_name or team.get('displayName', abbr)}
                home_score = competitor.get('score', '')
            else:
                away_team = {'abbr': abbr, 'cn': cn_name, 'en': en_name or team.get('displayName', abbr)}
                away_score = competitor.get('score', '')

        period = comp.get('status', {}).get('period', 0)
        clock = comp.get('status', {}).get('displayClock', '')

        # Get player leaders (top performers)
        players = []
        for competitor in comp.get('competitors', []):
            team_abbr = competitor.get('team', {}).get('abbreviation', '')
            team_name = TEAM_DISPLAY.get(team_abbr, (team_abbr, team_abbr))[0]

            leaders = competitor.get('leaders', [])
            for leader in leaders:
                stat_name = leader.get('name', '')
                if stat_name not in ['points', 'rebounds', 'assists']:
                    continue

                for athlete_leader in leader.get('leaders', []):
                    athlete = athlete_leader.get('athlete', {})
                    display_value = athlete_leader.get('displayValue', '')

                    player = {
                        'name_en': athlete.get('fullName', ''),
                        'name_cn': translate_name(athlete.get('fullName', '')),
                        'team': team_name,
                        'team_abbr': team_abbr,
                        'played': True,
                    }

                    # Map stat name to field
                    stat_map = {
                        'points': 'pts',
                        'rebounds': 'reb',
                        'assists': 'ast'
                    }
                    if stat_name in stat_map:
                        player[stat_map[stat_name]] = display_value.replace(' ', '')

                    players.append(player)

        game = {
            'title': f"{away_team['cn']} @ {home_team['cn']}" if away_team and home_team else e.get('name', 'Unknown'),
            'teams': [
                {'name': away_team['cn'], 'abbr': away_team['abbr']},
                {'name': home_team['cn'], 'abbr': home_team['abbr']}
            ] if away_team and home_team else [],
            'players': players,
            'status': status_name,
            'period': period,
            'clock': clock,
            'home_score': home_score,
            'away_score': away_score,
        }
        games.append(game)

    return games if games else None

# === HUPU FALLBACK ===
import sys as hupu_sys
SCRIPTS_DIR = os.path.join(BASE_DIR, 'scripts')
hupu_sys.path.insert(0, SCRIPTS_DIR)
try:
    from scrape_hupu import scrape_hupu_boxscore, get_hupu_games_for_date as _get_hupu_games
except:
    _get_hupu_games = None

def get_hupu_games_for_date(eastern_date):
    """Get games from Hupu for a specific date.

    Hupu stores games by Chinese date format.
    Returns list of game dicts with complete player stats.
    """
    if not _get_hupu_games:
        return None

    try:
        games = _get_hupu_games(eastern_date)
        if not games:
            return None

        result = []
        for game in games:
            # Transform Hupu data to match our format
            players = []
            for p in game.get('players', []):
                player = {
                    'name_en': p.get('name_en', ''),
                    'name_cn': p.get('name_cn', ''),
                    'team': p.get('team', ''),
                    'team_abbr': p.get('team_abbr', ''),
                    'played': p.get('played', True),
                    'mp': p.get('min', ''),
                    'pts': p.get('pts', ''),
                    'reb': p.get('reb', ''),
                    'ast': p.get('ast', ''),
                    'fg': p.get('fg', ''),
                    '3pt': p.get('three_pt', ''),
                    'ft': p.get('ft', ''),
                    'plus_minus': p.get('plus_minus', ''),
                }
                players.append(player)

            # Calculate scores from player points
            away_abbr = game.get('teams', [{}])[0].get('abbr', '') if len(game.get('teams', [])) > 0 else ''
            home_abbr = game.get('teams', [{}])[1].get('abbr', '') if len(game.get('teams', [])) > 1 else ''

            away_pts = sum(int(p.get('pts', 0) or 0) for p in players if p.get('team_abbr') == away_abbr)
            home_pts = sum(int(p.get('pts', 0) or 0) for p in players if p.get('team_abbr') == home_abbr)

            result.append({
                'title': game.get('title', ''),
                'teams': game.get('teams', []),
                'players': players,
                'status': 'STATUS_FINAL',
                'period': 4,
                'clock': '',
                'home_score': str(home_pts),
                'away_score': str(away_pts),
            })

        return result if result else None
    except Exception as e:
        print(f"Hupu fallback error: {e}")
        return None

def get_today_str():
    from datetime import datetime
    d = datetime.now()
    return f"{d.year}{d.month:02d}{d.day:02d}"

def warm_cache():
    """Pre-warm cache for recent dates (past 7 days) and popular players in background."""
    import threading
    from datetime import datetime, timedelta

    # Popular players to pre-cache (top NBA stars)
    POPULAR_PLAYERS = [
        "LeBron James", "Stephen Curry", "Kevin Durant", "Giannis Antetokounmpo",
        "Luka Doncic", "Joel Embiid", "Jayson Tatum", "Jaylen Brown",
        "Nikola Jokic", "Giannis Antetokounmpo", "Damian Lillard", "Devin Booker",
        "James Harden", "Kevin Durant", "Kawhi Leonard", "Paul George",
        "Anthony Davis", "Bradley Beal", "Zach LaVine", "Donovan Mitchell",
        "Trae Young", "Ja Morant", "De'Aaron Fox", "Pascal Siakam",
        "Bam Adebayo", "Jaren Jackson Jr.", "Paolo Banchero", "Victor Wembanyama",
        "Chet Holmgren", "Alperen Sengun", "Julius Randle", "Jalen Brunson",
        "Tyrese Maxey", "LaMelo Ball", "Anthony Edwards", "Shai Gilgeous-Alexander",
        "Domantas Sabonis", "DeMar DeRozan", "Karl-Anthony Towns", "Ricky Rubio",
        "Kyrie Irving", "Luka Doncic", "Khris Middleton", "Brook Lopez",
    ]

    def _warm_players():
        """Pre-cache popular players in background."""
        import time
        import hashlib
        cache_dir = os.path.join(DATA_DIR, 'player_cache')
        os.makedirs(cache_dir, exist_ok=True)

        # Deduplicate
        seen = set()
        unique_players = []
        for p in POPULAR_PLAYERS:
            if p not in seen:
                seen.add(p)
                unique_players.append(p)

        print(f"Warming cache for {len(unique_players)} popular players...")
        for i, name in enumerate(unique_players):
            cache_key = hashlib.md5(name.encode()).hexdigest()
            cache_file = os.path.join(cache_dir, f"{cache_key}.json")

            # Skip if already cached
            if os.path.exists(cache_file):
                continue

            print(f"  [{i+1}/{len(unique_players)}] Pre-caching {name}...")
            try:
                from player_stats import scrape_player
                data, err, _ = scrape_player(name, force_refresh=False)
                if data and not err:
                    print(f"    {name}: cached")
                else:
                    print(f"    {name}: failed ({err})")
                # Delay between requests to avoid rate limiting
                time.sleep(2)
            except Exception as e:
                print(f"    {name}: error ({e})")

    def _warm():
        print("Warming cache for recent dates...")
        dates_to_check = []
        for i in range(1, 8):
            d = datetime.now() - timedelta(days=i)
            dates_to_check.append(d.strftime('%Y%m%d'))

        for date_str in dates_to_check:
            if load_game_data(date_str) is None:
                print(f"  Pre-scraping {date_str}...")
                success, _, _ = scrape_date(date_str)
                if success:
                    print(f"  {date_str}: cached")
                else:
                    print(f"  {date_str}: no data")
            else:
                print(f"  {date_str}: already cached")

    # Start both warming tasks
    thread_dates = threading.Thread(target=_warm, daemon=True)
    thread_dates.start()

    thread_players = threading.Thread(target=_warm_players, daemon=True)
    thread_players.start()

if __name__ == '__main__':
    print('NBA Scoreboard - Open http://localhost:5001')
    warm_cache()
    app.run(host='0.0.0.0', port=5001, debug=False)
