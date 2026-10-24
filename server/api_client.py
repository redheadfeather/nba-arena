"""JSON-only transport with bounded concurrency, single-flight and persistent cache."""
from contextvars import ContextVar, copy_context
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import logging
from pathlib import Path
import sqlite3
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

log = logging.getLogger(__name__)
trace = ContextVar('trace', default=None)
warnings = ContextVar('warnings', default=None)


class DataUnavailable(Exception):
    pass


def warn(message):
    if warnings.get() is not None:
        warnings.get().append(message)


def parallel(fn, items):
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(copy_context().run, fn, item) for item in items]
        return [f.result() for f in futures]


class APIClient:
    HOSTS = {'site.api.espn.com', 'site.web.api.espn.com', 'sports.core.api.espn.com'}

    def __init__(self, path, timeout=10):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout
        self.locks = [threading.Lock() for _ in range(128)]
        with self.connect() as db:
            db.execute('PRAGMA journal_mode=WAL')
            db.execute('CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, body TEXT NOT NULL, fetched REAL NOT NULL)')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def get(self, url, ttl=300):
        # Follow only JSON resource references on the fixed provider allowlist.
        url = url.replace('http://', 'https://', 1)
        parsed = urlparse(url)
        if parsed.scheme != 'https' or parsed.hostname not in self.HOSTS or parsed.port not in (None, 443):
            raise DataUnavailable('数据源地址无效')
        key = hashlib.sha256(url.encode()).hexdigest()
        with self.locks[int(key[:4], 16) % len(self.locks)]:
            with self.connect() as db:
                row = db.execute('SELECT body, fetched FROM cache WHERE key=?', (key,)).fetchone()
            now = time.time()
            if row and now - row[1] < ttl:
                try:
                    return self.deliver(row[0], row[1], True, False)
                except ValueError:
                    row = None
            try:
                request = Request(url, headers={'User-Agent': 'NBA-Arena/2.0', 'Accept': 'application/json'})
                with urlopen(request, timeout=self.timeout) as response:
                    body = response.read(8_000_001)
                if len(body) > 8_000_000:
                    raise ValueError('Response too large')
                data = json.loads(body)
                if not isinstance(data, dict):
                    raise ValueError('Unexpected response type')
                body = json.dumps(data, ensure_ascii=False)
                with self.connect() as db:
                    db.execute('INSERT OR REPLACE INTO cache VALUES (?, ?, ?)', (key, body, now))
                    db.execute('DELETE FROM cache WHERE fetched < ?', (now - 90 * 86400,))
                return self.deliver(body, now, False, False)
            except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
                log.warning('API unavailable: %s: %s', parsed.path, exc)
                if row and now - row[1] < 7 * 86400:
                    try:
                        data = self.deliver(row[0], row[1], True, True)
                    except ValueError:
                        pass
                    else:
                        warn('数据源暂时不可用，正在展示最近保存的数据。')
                        return data
                raise DataUnavailable('数据源暂时无法连接，请稍后重试。') from exc

    @staticmethod
    def deliver(body, fetched, cached, stale):
        data = json.loads(body)
        if trace.get() is not None:
            trace.get().append({'fetched': fetched, 'cached': cached, 'stale': stale})
        return data
