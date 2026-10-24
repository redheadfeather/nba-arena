"""
BBR team stats scraper using Playwright.

This module scrapes NBA team roster and per-game statistics from
basketball-reference.com using Playwright's browser automation.

Data Source:
    Basketball Reference (BBR): https://www.basketball-reference.com/teams/

Playwright-Based Scraping Approach:
    Unlike traditional HTTP scraping with requests/BeautifulSoup, this module
    uses Playwright to:
    1. Launch a headless Firefox browser
    2. Navigate to BBR team pages (JavaScript-rendered content)
    3. Execute JavaScript within the page context to extract data
    4. Parse the returned data in Python

    This approach is necessary because BBR's team pages are heavily JavaScript-
    dependent, with statistics loaded dynamically and table data marked with
    data-stat attributes rather than simple column headers.

BBR Team Page URL Structure:
    https://www.basketball-reference.com/teams/{TEAM_ABBR}/{YEAR}.html
    Example: https://www.basketball-reference.com/teams/BOS/2026.html

Scraped Data:
    - Team metadata (team name extracted from page title)
    - Roster: List of player dictionaries with per-game statistics
    - Team totals: Per-game averages for the entire team

Note: This module only handles English data. Chinese translation is
      handled by the frontend API layer.
"""

def get_team_roster_and_stats(team_abbr, year='2026'):
    """Scrape team roster and per-game stats from BBR.

    Uses Playwright to launch a headless Firefox browser, navigate to the
    team's BBR page, and extract roster and statistics using JavaScript
    evaluation within the page context.

    BBR Team Page Structure:
        - Page title contains team name: "{YYYY}-{YYYY} {Team Name} Roster"
        - Main stats table has id="per_game_stats"
        - Table has <tbody> with one <tr> per player
        - Each player row has <td data-stat="..."> for each stat
        - Team totals are in <tfoot> of the table
        - Player names are in <td data-stat="name_display"> with nested <a> tag

    Args:
        team_abbr: NBA team abbreviation (e.g., 'LAL', 'BOS', 'GSW')
        year: Season year (default: '2026'). For full season, use the year
              the season ended in (e.g., 2025-26 season = '2026')

    Returns:
        Tuple: (data_dict, error_message, from_cache)
        - data_dict on success containing:
            - 'team_abbr': Team abbreviation used
            - 'team_name': Full team name extracted from page title
            - 'season': Season year
            - 'roster': List of player dicts with per-game stats
            - 'totals': Team totals from table footer
        - error_message: None on success, error description on failure
        - from_cache: Always False (team stats are not cached in this function)

        Returns (None, error_message, None) on failure

    Playwright JavaScript Extraction:
        The scraping uses page.evaluate() to run JavaScript directly in the
        browser context, which:
        1. Queries the per_game_stats table by ID
        2. Iterates tbody rows, skipping header rows (class contains 'partial' or 'thead')
        3. For each player row, extracts all td[data-stat] attributes
        4. Extracts player name from td[data-stat="name_display"] (preferring nested <a> text)
        5. Filters out the "Team Totals" row
        6. From tfoot, extracts team total statistics
    """
    from playwright.sync_api import sync_playwright

    # Build BBR team page URL
    # Format: /teams/{ABBR}/{YEAR}.html
    url = f'https://www.basketball-reference.com/teams/{team_abbr}/{year}.html'

    # Launch headless Firefox browser via Playwright
    # sync_playwright() context manager ensures browser is properly closed
    with sync_playwright() as p:
        browser = p.firefox.launch()
        page = browser.new_page()
        try:
            # Navigate to team page with 20 second timeout
            page.goto(url, timeout=20000)
            # Wait 3 seconds for JavaScript to render dynamic content
            page.wait_for_timeout(3000)
        except Exception as e:
            browser.close()
            return None, f'Failed to load page: {e}', None

        # Check if page loaded successfully or returned 404
        title = page.title()
        if 'Page Not Found' in title or '404' in title:
            browser.close()
            return None, f'Team {team_abbr} not found for {year}', None

        try:
            # === EXTRACT TEAM NAME FROM PAGE TITLE ===
            # BBR titles follow format: "2019-20 Los Angeles Lakers Roster"
            # We use regex to extract team name between year and "Roster"
            team_name = page.evaluate(
                "() => { "
                "const title = document.title; "
                "const m = title.match(/^[\\d-]+\\s+(.+?)\\s+Roster/); "
                "return m ? m[1].trim() : ''; "
                "}"
            )

            # === EXTRACT ROSTER AND STATS VIA JAVASCRIPT ===
            # This JavaScript runs in the browser context and extracts:
            # 1. All player rows from tbody (skipping header rows)
            # 2. Per-player statistics from td[data-stat] attributes
            # 3. Team totals from tfoot
            result = page.evaluate(
                "() => { "
                "const table = document.getElementById('per_game_stats'); "
                "if (!table) return null; "

                "const roster = []; "
                "const rows = table.querySelectorAll('tbody tr'); "
                "rows.forEach(row => { "
                "// Skip header rows (they have 'partial' or 'thead' class) "
                "const is_hdr = row.className.includes('partial') || row.className.includes('thead'); "
                "if (is_hdr) return; "

                "const cells = row.querySelectorAll('td'); "
                "if (cells.length < 1) return; "

                "// Build stats object from all data-stat attributes "
                "const stats = {}; "
                "let name = ''; "
                "cells.forEach(c => { "
                "const stat = c.getAttribute('data-stat'); "
                "if (stat) stats[stat] = c.textContent.trim(); "
                "// Extract player name from name_display cell, preferring link text "
                "if (stat === 'name_display') { "
                "const a = c.querySelector('a'); "
                "name = a ? a.textContent.trim() : c.textContent.trim(); "
                "} "
                "}); "

                "// Skip the 'Team Totals' summary row "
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

                "// Extract team totals from table footer "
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

            # Return structured data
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
