# Server / 服务器

Flask 后端 for NBA Arena

## English

Flask backend for NBA Arena.

### Setup

```bash
pip install -r requirements.txt
playwright install firefox
```

### Running

```bash
python server/app.py
```

The server runs on http://localhost:5000

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Serve frontend |
| `/api/live` | GET | Live NBA scores |
| `/api/games/<date>` | GET | Games for date (YYYYMMDD) |
| `/api/player/<name>` | GET | Player career stats |
| `/api/player/search` | GET | Search players by name |
| `/api/player/async/<name>` | GET | Start async player fetch |
| `/api/player/job/<job_id>` | GET | Check async job status |
| `/api/player/jobs` | GET | List all jobs |

### Modules

- `app.py` - Main Flask application
- `scraper/player_stats.py` - Basketball Reference scraper
- `utils/cache.py` - Cache management utilities

### Scraper

The player stats scraper uses Playwright to fetch data from Basketball Reference. Key features:

- Rate limiting to avoid 429 errors
- 7-day disk cache
- In-memory LRU cache
- Progress callbacks for async operations
- Career totals calculation

---

## 中文

NBA Arena 的 Flask 后端服务。

### 环境设置

```bash
pip install -r requirements.txt
playwright install firefox
```

### 运行

```bash
python server/app.py
```

服务器运行在 http://localhost:5000

### API 接口

| 接口 | 方法 | 描述 |
|----------|--------|-------------|
| `/` | GET | 提供前端页面 |
| `/api/live` | GET | NBA 实时比分 |
| `/api/games/<date>` | GET | 比赛数据 (YYYYMMDD格式) |
| `/api/player/<name>` | GET | 球员生涯统计 |
| `/api/player/search` | GET | 按名字搜索球员 |
| `/api/player/async/<name>` | GET | 启动异步球员获取 |
| `/api/player/job/<job_id>` | GET | 查看异步任务状态 |
| `/api/player/jobs` | GET | 列出所有任务 |

### 模块

- `app.py` - Flask 主应用
- `scraper/player_stats.py` - Basketball Reference 爬虫
- `utils/cache.py` - 缓存管理工具

### 爬虫

球员数据爬虫使用 Playwright 从 Basketball Reference 获取数据。主要特性：

- 限流控制避免 429 错误
- 7天磁盘缓存
- 内存 LRU 缓存
- 异步操作进度回调
- 生涯总计自动计算
