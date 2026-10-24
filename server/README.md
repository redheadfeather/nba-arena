# Server

新版入口为 `python -m server.app`，默认监听 `http://127.0.0.1:5001`。

只需要根目录 `requirements.txt` 中的 Python 依赖。`app.py` 提供路由与验证，`provider.py` 适配 ESPN JSON 接口，`api_client.py` 管理 HTTP、并发去重和 SQLite 缓存。

不启动 Playwright、不解析网页、不启动抓取任务线程。`scraper/` 和 `utils/` 是保留的历史实现，不在新版运行链路中。

启动、接口、数据口径和测试说明见根目录 README.md。
