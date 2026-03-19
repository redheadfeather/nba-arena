#!/usr/bin/env python3
"""
Expand PLAYER_NAMES_CN dictionary by fetching all NBA players from 2008 onwards
and translating missing names using Google Translate.
Uses a single browser instance for all seasons (much faster).
"""
import sys
import os
import re
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT_PATH = os.path.join(BASE_DIR, 'data', 'player_names_cn.py')

# Load existing dictionary
with open(DICT_PATH, 'r', encoding='utf-8') as f:
    content = f.read()

existing_names = {}
for line in content.split('\n'):
    line = line.strip()
    if ':' in line:
        match = re.match(r'''\s*['"]([^'"]+)['"]:\s*['"]([^'"]+)['"]''', line)
        if match:
            existing_names[match.group(1)] = match.group(2)

print(f"Loaded {len(existing_names)} existing entries")

from deep_translator import GoogleTranslator
translator = GoogleTranslator(source='en', target='zh-CN')

def translate_batch(names, batch_size=15):
    """Translate a batch of names."""
    try:
        results = translator.translate_batch(names)
        return results
    except Exception as e:
        print(f"\nBatch translation error: {e}")
        return None

def get_season_players(page, year):
    """Fetch all unique player names from a given NBA season using an existing page."""
    url = f"https://www.basketball-reference.com/leagues/NBA_{year}_per_game.html"
    page.goto(url, timeout=60000)
    page.wait_for_load_state('domcontentloaded', timeout=30000)
    page.wait_for_timeout(1500)

    players = set()
    try:
        table = page.locator('div#all_per_game_stats table')
        if table.count() > 0:
            rows = table.locator('tbody tr').all()
            for row in rows:
                row_class = row.get_attribute('class') or ''
                if 'thead' in row_class:
                    continue
                cells = row.locator('td')
                if cells.count() > 0:
                    name = cells.nth(0).text_content()
                    if name and len(name) > 1 and 'Player' not in name:
                        players.add(name.strip())
    except Exception as e:
        print(f"\nError parsing page: {e}")

    return players

def format_entry(en_name, zh_name):
    safe_en = en_name.replace('"', '\\"')
    return f'    "{safe_en}": "{zh_name}",'

def main():
    from playwright.sync_api import sync_playwright

    print("NBA Player Dictionary Expander (2008 onwards)")
    print("=" * 50)

    all_players = set()

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        page = browser.new_page()

        # Fetch all seasons with a SINGLE browser instance
        for year in range(2008, 2027):
            print(f"Fetching {year}-{year+1}...", end=' ', flush=True)
            try:
                players = get_season_players(page, year)
                need_trans = len([p for p in players if p not in existing_names])
                all_players.update(players)
                print(f"{len(players)} players ({need_trans} need translation)")
            except Exception as e:
                print(f"Error: {e}")

        browser.close()

    print(f"\nTotal unique players: {len(all_players)}")

    # Find missing
    missing = sorted([p for p in all_players if p not in existing_names])
    print(f"Missing translations: {len(missing)}")

    if not missing:
        print("Nothing to add!")
        return

    # Translate in batches
    print(f"\nTranslating {len(missing)} names...")
    new_entries = {}
    batch_size = 15

    for i in range(0, len(missing), batch_size):
        batch = missing[i:i+batch_size]
        sys.stdout.write(f"\r  [{min(i+batch_size, len(missing))}/{len(missing)}]")
        sys.stdout.flush()

        try:
            results = translate_batch(batch)
            if results:
                for name, zh in zip(batch, results):
                    if zh and zh.strip() and zh.strip() != name:
                        new_entries[name] = zh.strip()
        except Exception as e:
            print(f"\nBatch error at {i}: {e}")
            for name in batch:
                try:
                    zh = translator.translate(name)
                    if zh and zh.strip() and zh.strip() != name:
                        new_entries[name] = zh.strip()
                    time.sleep(0.25)
                except:
                    pass

        time.sleep(0.5)  # Rate limit between batches

    print(f"\n\nSuccessful translations: {len(new_entries)}")

    if not new_entries:
        print("No new entries to add.")
        return

    # Update dictionary file
    with open(DICT_PATH, 'r', encoding='utf-8') as f:
        current_content = f.read()

    lines = current_content.rstrip().split('\n')
    if lines and lines[-1].strip() == '}':
        lines = lines[:-1]

    for name, cn_name in sorted(new_entries.items()):
        lines.append(format_entry(name, cn_name))
    lines.append('}')

    with open(DICT_PATH, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')

    print(f"Updated {DICT_PATH}")
    print(f"Total entries now: ~{len(existing_names) + len(new_entries)}")

if __name__ == "__main__":
    main()
