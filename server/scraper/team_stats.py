"""
BBR team stats scraper using Playwright.
Scrapes team roster and per-game stats from basketball-reference.com.
"""

def get_team_roster_and_stats(team_abbr, year='2026'):
    """Scrape team roster and per-game stats from BBR.

    Returns dict with:
      - team_abbr, team_name, season
      - roster: list of player dicts with per-game stats
      - totals: team totals (per-game averages)
    """
    from playwright.sync_api import sync_playwright

    url = f'https://www.basketball-reference.com/teams/{team_abbr}/{year}.html'

    with sync_playwright() as p:
        browser = p.firefox.launch()
        page = browser.new_page()
        try:
            page.goto(url, timeout=20000)
            page.wait_for_timeout(3000)
        except Exception as e:
            browser.close()
            return None, f'Failed to load page: {e}', None

        title = page.title()
        if 'Page Not Found' in title or '404' in title:
            browser.close()
            return None, f'Team {team_abbr} not found for {year}', None

        try:
            # Get team name from page title
            team_name = page.evaluate(
                "() => { "
                "const title = document.title; "
                "const m = title.match(/^[\\d-]+\\s+(.+?)\\s+Roster/); "
                "return m ? m[1].trim() : ''; "
                "}"
            )

            # Get roster + per-game stats
            result = page.evaluate(
                "() => { "
                "const table = document.getElementById('per_game_stats'); "
                "if (!table) return null; "

                "const roster = []; "
                "const rows = table.querySelectorAll('tbody tr'); "
                "rows.forEach(row => { "
                "const is_hdr = row.className.includes('partial') || row.className.includes('thead'); "
                "if (is_hdr) return; "

                "const cells = row.querySelectorAll('td'); "
                "if (cells.length < 1) return; "

                "const stats = {}; "
                "let name = ''; "
                "cells.forEach(c => { "
                "const stat = c.getAttribute('data-stat'); "
                "if (stat) stats[stat] = c.textContent.trim(); "
                "if (stat === 'name_display') { "
                "const a = c.querySelector('a'); "
                "name = a ? a.textContent.trim() : c.textContent.trim(); "
                "} "
                "}); "

                "if (name && name !== 'Team Totals') { "
                "roster.push({ "
                "'name_en': name, "
                "'name_cn': '', "
                "'pos': stats['pos'] || '', "
                "'age': stats['age'] || '', "
                "'games': stats['games'] || '', "
                "'games_started': stats['games_started'] || '', "
                "'mp': stats['mp_per_g'] || '', "
                "'fg': stats['fg_per_g'] || '', "
                "'fga': stats['fga_per_g'] || '', "
                "'fg_pct': stats['fg_pct'] || '', "
                "'3pt': stats['fg3_per_g'] || '', "
                "'3pta': stats['fg3a_per_g'] || '', "
                "'3p_pct': stats['fg3_pct'] || '', "
                "'ft': stats['ft_per_g'] || '', "
                "'fta': stats['fta_per_g'] || '', "
                "'ft_pct': stats['ft_pct'] || '', "
                "'orb': stats['orb_per_g'] || '', "
                "'drb': stats['drb_per_g'] || '', "
                "'reb': stats['trb_per_g'] || '', "
                "'ast': stats['ast_per_g'] || '', "
                "'stl': stats['stl_per_g'] || '', "
                "'blk': stats['blk_per_g'] || '', "
                "'tov': stats['tov_per_g'] || '', "
                "'pf': stats['pf_per_g'] || '', "
                "'pts': stats['pts_per_g'] || '', "
                "}); "
                "} "
                "}); "

                "const tfoot = table.querySelector('tfoot'); "
                "const totals = {}; "
                "if (tfoot) { "
                "const allCells = tfoot.querySelectorAll('th, td'); "
                "allCells.forEach(c => { "
                "const stat = c.getAttribute('data-stat'); "
                "if (stat) totals[stat] = c.textContent.trim(); "
                "}); "
                "} "

                "return { roster, totals }; "
                "}"
            )

            browser.close()

            if not result:
                return None, 'Failed to parse page', None

            return {
                'team_abbr': team_abbr,
                'team_name': team_name,
                'season': year,
                'roster': result['roster'],
                'totals': result['totals'],
            }, None, False

        except Exception as e:
            browser.close()
            return None, str(e), None
