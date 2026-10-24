"""Build the searchable NBA player catalog from structured ESPN JSON APIs.

Run from the project root: python -m scripts.sync_player_index
This is an explicit maintenance task, never part of a search request/startup.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from server.api_client import APIClient, DataUnavailable
from server.provider import ESPNProvider

ROOT = Path(__file__).resolve().parents[1]


def main():
    provider = ESPNProvider(APIClient(ROOT / 'data' / 'api_cache.sqlite3'))
    now = datetime.now(ZoneInfo('America/New_York'))
    latest = now.year + (now.month >= 10)
    entries = {}
    current = provider.client.get('https://sports.core.api.espn.com/v3/sports/basketball/nba/athletes?limit=1000', 86400)
    for item in current.get('items', []):
        entries[str(item['id'])] = {'id': str(item['id']), 'displayName': item['displayName'], 'active': item.get('active', False), 'last_season': latest}
    missing = []

    def load(year):
        try:
            return year, provider.season_players(year)
        except DataUnavailable:
            return year, None

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(load, year) for year in range(latest, 1980, -1)]
        for future in as_completed(futures):
            year, players = future.result()
            if players is None:
                missing.append(year)
                print(f'{year}: unavailable', flush=True)
                continue
            for player in players:
                entry = entries.setdefault(player['id'], {'id': player['id'], 'displayName': player['name_en'], 'active': False, 'last_season': year})
                entry['last_season'] = max(entry['last_season'], year)
                if player.get('image'):
                    entry['headshot'] = {'href': player['image']}
                if player.get('position'):
                    entry['position'] = {'abbreviation': player['position']}
            print(f'{year}: {len(players)} players; catalog {len(entries)}', flush=True)

    if len(entries) < 1000 or not any(p['displayName'] == 'Kobe Bryant' for p in entries.values()):
        raise RuntimeError('Historical catalog incomplete; keeping the previous index.')
    result = {'updated_at': datetime.now(timezone.utc).isoformat(), 'source': 'ESPN JSON season statistics and athlete catalog',
              'first_season': 1981, 'last_season': latest, 'missing_seasons': sorted(missing),
              'players': sorted(entries.values(), key=lambda p: p['displayName'])}
    output = ROOT / 'server' / 'players.json'
    output.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'Saved {len(entries)} players to {output}', flush=True)


if __name__ == '__main__':
    main()
