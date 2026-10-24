# NBA Arena

一个面向中文球迷的 NBA 数据分析网站。新版通过 **ESPN 的结构化 JSON 接口** 获取数据，不启动浏览器、不解析 HTML、不运行抓取任务，也不需要 API Key。

界面采用深绿色侧栏、暖白数据面板与荧光绿强调色，结合球场线条、球队标志、球员照片、比分看板和统计图表。适配桌面、平板与手机。

## 功能

- **全场视野**：比赛日简报、焦点对决、比分速递、球员榜与联盟排名。
- **比赛中心**：日期查询、直播/待开赛/已结束筛选、关注球队筛选；打开比赛查看分节比分、完整技术统计、球队对照和最后阶段的比赛事件。
- **球员档案**：现役与退役球员的中英文搜索、生涯总计和场均、常规赛/季后赛切换、逐赛季曲线、荣誉和赛季明细。
- **球队与排名**：东西部排名、表头排序、按赛季查看球队统计与阵容。
- **数据风向标**：得分、篮板、助攻、抢断、盖帽与 PER 排行榜。
- **球员对比**：搜索任意两位球员，比较生涯或所选赛季的常规赛场均数据；提供雷达图及逐项对比。
- **我的主场**：在浏览器中保存关注球队与球员，查看关注球队的比赛，无需登录。
- **CSV 导出**：球员赛季数据、球队阵容、联盟排名、排行榜、球员对比和比赛技术统计。

## 启动

需要 Python 3.10 或以上版本。Node.js 仅用于运行浏览器测试，不是网站的运行依赖。

Windows PowerShell：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m server.app
```

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m server.app
```

打开 http://127.0.0.1:5001 。也兼容 `python server/app.py`。

可选环境变量：`HOST`（默认 `127.0.0.1`）、`PORT`（默认 `5001`）、`NBA_CACHE_PATH`（SQLite 缓存路径）。内置 Flask 服务用于本地开发；部署时使用 WSGI 服务加载 `server.app:app`。

## 数据与统计口径

- **比赛日期**统一采用美国东部比赛日，不随历史年份改变；开赛时间在界面中转换为北京时间，时区使用 `zoneinfo` 处理夏令时。
- **赛季参数**使用赛季结束年份，例如 `2026` 表示 `2025–26` 赛季。
- **生涯总计**直接使用数据源的总计字段，不用四舍五入后的场均数据反推，不重复累计交易赛季。
- **赛季轨迹**每赛季优先使用汇总行；没有汇总行时按出场数合并分球队场均。赛季明细保留分球队记录。
- **历史阵容**根据带有赛季校验的完整赛季出场记录筛选，并读取全部分页。当前赛季有实时阵容时按球员 ID 关联统计；历史页显示实际出场球员，不冒充任意历史时点的阵容快照。交易球员统计可能包含同赛季其他球队的表现，页面有相应说明。
- **直播更新**在今日比赛仍进行或尚未开赛时启用；首页/比赛列表直播约每 30 秒刷新，待开赛约每 60 秒刷新。比赛分析弹窗打开期间每 10 秒同步进行中比赛的比分、节次与实际计时，待开赛每 30 秒同步；支持手动刷新与网络失败后重试。弹窗关闭、比赛结束或浏览器切到后台会停止弹窗轮询，返回前台时恢复。计时不会在本地自行倒数，以免忽略暂停；节末、中场、加时、计时缺失分别展示。
- **榜单**遵循数据源的排名和出场资格要求。赛季初可能还没有完整榜单。
- **缺失值**显示为 `—`，零仍显示为零；数据源不可用时显示错误，不注入演示比分。薪资、BBR 专有高级指标等没有可靠接口覆盖的字段不再作为完整数据承诺。
- 这些公开 JSON 接口不是带 SLA 的商业数据服务，可能变更或暂不可用。数据适配器集中在 `server/provider.py`，便于以后更换供应商。

## 缓存与运行结构

```text
web/                  原生 JavaScript、CSS、HTML
server/app.py         Flask 路由、验证、统一响应
server/provider.py    ESPN JSON 数据适配器
server/api_client.py  HTTP、SQLite 缓存、同键并发去重
server/names.json     随项目提供的中文译名字典
server/players.json   从真实 JSON 接口生成的现役/历史球员 ID 名录
tests/                后端回归、浏览器测试、真实 API 响应样本
data/api_cache.sqlite3  运行时生成，已忽略
```

比分缓存 30 秒，生涯/球队统计约 1 小时，球员与球队参考信息最长 24 小时。数据源故障时最多返回 7 天内的旧缓存，并在界面标注；每个响应携带来源、更新时间、缓存状态及缺失提示。没有后台爬虫或任务线程，前端无需轮询抓取任务。

除名录维护脚本 `scripts/sync_player_index.py` 外，旧 `scripts/`、`server/scraper/`、`server/utils/` 为历史实现，保留以避免丢失原有工作。**新版入口不导入或调用这些文件**，旧 Playwright 抓取依赖不在运行时 requirements 中。旧 `data/player_cache/` 和比赛 JSON 不作为新版数据源。此次重构前的工作区副本还保存在本机 `.work/legacy/`，不提交。

## 球员搜索与历史名录

搜索优先使用随项目提供的 `server/players.json`，包含从 ESPN 当前球员目录及 1981 年起可用赛季统计中合并出的历史球员 ID。退役球员不再依赖只返回当前球员的在线搜索；中文间隔号、连字符、空格及英文大小写统一匹配。名录未命中时才查询在线搜索，以发现新球员。

名录覆盖以 ESPN 实际提供的历史记录为准，早期年份可能不完整，不保证包含所有 NBA 历史球员。维护时可运行 `python -m scripts.sync_player_index` 从结构化 JSON 更新名录；此操作不会在启动或每次搜索时执行，也不解析网页。

首页赛场速递的左右箭头先翻阅当天全部比赛：宽屏每组 3 场，窄屏逐场展示，只有到达当天首尾才切换日期；向前跨日时定位到前一天最后一组。底部显示当前范围和当天比赛总数。直接选择日期则从第一组开始，直播刷新保留当前组。日期切换只请求比赛接口，局部更新比赛信息；球员榜单、联盟排名和日期选择器保留，支持取消过期请求及区域内重试。

## 验证

在已激活虚拟环境的终端中：

```bash
python -m unittest discover -s tests -p "test_*.py" -v
npm ci
npx playwright install chromium
npm run test:e2e
```

浏览器测试自行启动 `127.0.0.1:5002` 的测试服务，使用 `tests/fixtures/` 中的真实 JSON 样本，覆盖主要页面、搜索竞态、下载、关注持久化、故障恢复、直播轮询与 390px 手机布局。真实数据源可用性需另外运行主服务验证；测试服务不用于演示或生产。

可用 `PLAYWRIGHT_CHROMIUM_EXECUTABLE` 指定已有 Chromium，`PYTHON` 指定测试服务的 Python 解释器。

## API

成功响应统一为 `{ "data": ..., "meta": { "source", "updated_at", "cached", "stale", "warnings", "date_convention" } }`；参数错误为 400，数据源不可用为 502。

| 路径 | 用途 |
|---|---|
| `/api/config` | 当前赛季、美国东部比赛日、功能列表 |
| `/api/health` | 本地服务健康状态，不请求上游 |
| `/api/games/YYYYMMDD` | 所选比赛日赛程与比分 |
| `/api/live` | 今日赛程与比分 |
| `/api/game/ID` | 分节比分、球员统计、球队统计、比赛事件 |
| `/api/player/search?q=名字` | 中英文球员搜索 |
| `/api/player/ID?type=regular` | 常规赛生涯，`type=playoffs` 为季后赛 |
| `/api/teams` | 球队目录 |
| `/api/standings?season=2026` | 东西部排名 |
| `/api/team/ID?season=2026` | 历史赛季球队统计与阵容 |
| `/api/leaders?season=2026&metric=pts` | 榜单；支持 pts/reb/ast/stl/blk/per |

ID 均使用 ESPN 的球员/球队/比赛 ID。旧按姓名取详情、抓取任务、任务状态、`roster`/`stats` 分离接口已由新前端和统一接口替代。

## License

MIT。球队标志、球员图片和比赛数据分别归其权利人所有。
