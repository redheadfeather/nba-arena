# NBA Arena / NBA 球场

NBA 球员数据与比赛信息查看器，提供生涯统计、实时比分和球员对比功能。

[English](#english) | [中文](#中文)

## Highlights

- **Zero API Keys Required** — All NBA data is fetched directly from public sources (Basketball Reference, ESPN, Hupu) via web scraping; no registration or API keys needed
- **Real-time Data** — Live scores and up-to-date standings pulled directly from ESPN
- **Multi-source Fusion** — Combines BBR for deep historical stats, ESPN for live data, and Hupu for Chinese name translations
- **Full-season History** — Browse any team's roster and stats going back to the 2010 season
- **Current Roster Accuracy** — For the current season, cross-references BBR data with ESPN's live roster to filter out traded players
- **Frontend Caching** — Team roster and stats pages are cached for 30 minutes to avoid repeated slow Playwright scrapes

---

## English

NBA player stats and game data viewer featuring career statistics, live scores, and player comparison.

### Quick Start

**Prerequisites:** Python 3.8+, Node.js (for Playwright)

```bash
pip install -r requirements.txt
playwright install firefox
python server/app.py
```
Open http://localhost:5001 in your browser.

### Features

- **Live Scores**: Real-time NBA game scores from ESPN
- **Game History**: Search historical game data by date
- **Player Stats**: Search any NBA player for career statistics
- **Player Comparison**: Compare two players side by side
- **Career Totals**: Automatic calculation of career aggregates
- **Team Standings**: Live conference standings from ESPN, sorted by win percentage
- **Team Roster**: Per-game stats for every player on a team, filterable by season (2010–present)
- **Team Stats**: Team total per-game averages (scoring, rebounding, etc.) by season
- **Clickable Player Names**: Click any player name in game or roster view to jump directly to their stats page

### Project Structure

```
nba-arena/
├── server/                 # Flask backend
│   ├── app.py             # Main server entry point
│   └── scraper/           # Web scraping modules
│       ├── player_stats.py # Player stats scraper (BBR + Hupu)
│       ├── team_stats.py   # Team roster/stats scraper (BBR)
│       └── hupu_parser.py   # Hupu game data parser
├── web/                   # Frontend
│   ├── index.html
│   ├── css/styles.css
│   └── js/app.js
├── data/                  # Runtime data (cached stats)
├── scripts/                # Scraping scripts
│   ├── scrape_hupu.py
│   └── nba_daily_scrape.py
└── requirements.txt
```

### Tech Stack

- **Backend**: Flask, Playwright (Firefox)
- **Frontend**: Vanilla JavaScript, CSS3
- **Data Sources**: Basketball Reference, ESPN, Hupu

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Serve frontend |
| `/api/live` | GET | Live scores |
| `/api/games/<date>` | GET | Game data for date (YYYYMMDD) |
| `/api/player/<name>` | GET | Player stats |
| `/api/player/search?q=<query>` | GET | Search players |
| `/api/player/async/<name>` | GET | Async player fetch |
| `/api/player/job/<job_id>` | GET | Job status |
| `/api/teams` | GET | List of all 30 NBA teams |
| `/api/standings` | GET | Live conference standings |
| `/api/team/<abbr>` | GET | Basic team info |
| `/api/team/<abbr>/roster?year=<YYYY>` | GET | Team roster with per-game stats |
| `/api/team/<abbr>/stats?year=<YYYY>` | GET | Team total per-game averages |

### License

MIT

---

## 中文

NBA 球员数据与比赛信息查看器，提供生涯统计、实时比分和球员对比功能。

### 项目亮点

- **无需 API Key** — 所有 NBA 数据直接从 Basketball Reference、ESPN、虎扑等公开来源爬取，无需注册、无需付费
- **实时数据** — 实时比分和最新联盟排名直接从 ESPN 获取
- **多源融合** — 聚合 BBR 历史统计、ESPN 实时数据、虎扑中文名字翻译
- **完整赛季历史** — 可查看任意球队 2010 年至今的阵容和统计数据
- **当前阵容准确性** — 当前赛季将 BBR 数据与 ESPN 实时阵容交叉对比，自动过滤已被交易的球员
- **前端缓存** — 球队阵容和数据页面缓存 30 分钟，避免重复调用耗时的 Playwright 爬虫

### 快速开始

**环境要求：** Python 3.8+、Node.js（用于 Playwright）

```bash
pip install -r requirements.txt
playwright install firefox
python server/app.py
```
在浏览器中打开 http://localhost:5001。

### 功能

- **实时比分**：来自 ESPN 的 NBA 实时比赛比分
- **历史比赛**：按日期搜索历史比赛数据
- **球员数据**：搜索任意 NBA 球员的生涯统计数据
- **球员对比**：两名球员并排对比
- **生涯总计**：自动计算生涯数据汇总
- **球队排名**：来自 ESPN 的联盟排名表，按胜率从高到低排序
- **球队阵容**：球员场均数据，支持按赛季查看（2010 年至今）
- **球队数据**：球队场均得分/篮板/助攻等详细数据，按赛季查看
- **球员名可点击**：在比赛页面或球队阵容页面点击球员名字，直接跳转到该球员的数据页面

### 项目结构

```
nba-arena/
├── server/                 # Flask 后端
│   ├── app.py             # 服务器入口
│   └── scraper/           # 网页爬虫模块
│       ├── player_stats.py # 球员统计爬虫（BBR + Hupu）
│       ├── team_stats.py   # 球队阵容/数据爬虫（BBR）
│       └── hupu_parser.py   # 虎扑比赛数据解析器
├── web/                   # 前端
│   ├── index.html
│   ├── css/styles.css
│   └── js/app.js
├── data/                  # 运行时数据（缓存）
├── scripts/                # 爬虫脚本
│   ├── scrape_hupu.py
│   └── nba_daily_scrape.py
└── requirements.txt
```

### 技术栈

- **后端**：Flask, Playwright (Firefox)
- **前端**：原生 JavaScript, CSS3
- **数据源**：Basketball Reference, ESPN, 虎扑

### API 接口

| 接口 | 方法 | 描述 |
|----------|--------|-------------|
| `/` | GET | 提供前端页面 |
| `/api/live` | GET | 实时比分 |
| `/api/games/<date>` | GET | 指定日期的比赛 (YYYYMMDD) |
| `/api/player/<name>` | GET | 球员生涯数据 |
| `/api/player/search?q=<query>` | GET | 搜索球员 |
| `/api/player/async/<name>` | GET | 异步获取球员数据 |
| `/api/player/job/<job_id>` | GET | 任务状态 |
| `/api/teams` | GET | 全部 30 支 NBA 球队列表 |
| `/api/standings` | GET | 联盟实时排名 |
| `/api/team/<abbr>` | GET | 球队基本信息 |
| `/api/team/<abbr>/roster?year=<YYYY>` | GET | 球队阵容及场均数据 |
| `/api/team/<abbr>/stats?year=<YYYY>` | GET | 球队场均数据统计 |

### 许可证

MIT

---

## Vibe Coding 开发方式

本项目完全通过 **Vibe Coding**（氛围编程）方式完成——由 AI 助手根据自然语言需求驱动代码编写，开发者只需描述想法和目标，AI 负责实现。

### 使用的工具

| 工具 | 版本 | 用途 |
|------|------|------|
| **Claude Code** | 2.1.76 | AI 编程 CLI 工具，驱动整个开发流程 |
| **MiniMax-M2.7** | — | 运行于 Claude Code 上的大模型，负责代码生成与推理 |

**配置亮点：**
- `ANTHROPIC_MODEL: MiniMax-M2.7` — 使用 MiniMax 作为默认模型
- `API_TIMEOUT_MS: 3000000` — 单次 API 调用超时 50 分钟，支持长时任务
- `superpowers` 插件 — 提供系统性调试、代码审查等增强能力

### 开发流程

```
需求提出 → AI 理解 → 代码实现 → 自动检查 → 修复迭代
```

1. **需求描述**：开发者用自然语言描述功能（如"加一个球队排名页面"）
2. **AI 规划**：使用 Plan Mode 分析现有代码，设计实现方案
3. **代码生成**：AI 直接编写 Flask 后端、前端 JS/CSS 代码
4. **边做边测**：开发过程中用 curl 实时测试 API，验证功能正确性
5. **迭代修复**：根据测试结果和用户反馈不断调整

### 数据来源

| 来源 | 用途 |
|------|------|
| **Basketball Reference** | 球员/球队历史统计（Playwright 爬取） |
| **ESPN** | 实时比分、联盟排名、球队现役阵容 |
| **虎扑** | 中文球员名字翻译 |
