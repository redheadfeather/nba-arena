from playwright.sync_api import sync_playwright
import json

with sync_playwright() as p:
    browser = p.firefox.launch(headless=True)
    page = browser.new_page()

    # 访问 ESPN 比赛页面
    page.goto('https://www.espn.com/nba/scoreboard/_/date/20260317')
    page.wait_for_load_state('networkidle')
    page.wait_for_timeout(3000)

    # 获取页面内容
    content = page.content()

    # 尝试获取球员数据
    # 先截图看看页面结构
    page.screenshot(path='D:/vibe-coding-proj/job-review/nba_scoreboard.png', full_page=True)

    print("Page loaded, content length:", len(content))

    # 尝试找到比赛链接
    game_links = page.locator('a[href*="/nba/game/_/gameId/"]').all()
    print(f"Found {len(game_links)} game links")

    for link in game_links[:5]:
        print(link.get_attribute('href'))

    browser.close()
