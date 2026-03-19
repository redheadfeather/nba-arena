"""
Cache management utilities for NBA Job Review.
"""
import os
import json
import time
import hashlib
from threading import Lock

class CacheManager:
    """Thread-safe cache manager for player data."""

    def __init__(self, cache_dir, max_age_hours=168):
        """Initialize cache manager.

        Args:
            cache_dir: Directory to store cache files
            max_age_hours: Maximum age of cache files in hours (default: 7 days)
        """
        self.cache_dir = cache_dir
        self.max_age_hours = max_age_hours
        self._lock = Lock()
        os.makedirs(cache_dir, exist_ok=True)

    def get_cache_path(self, key):
        """Get the cache file path for a given key."""
        cache_key = hashlib.md5(key.encode()).hexdigest()
        return os.path.join(self.cache_dir, f"{cache_key}.json")

    def get(self, key):
        """Get cached data if exists and not expired.

        Args:
            key: Cache key (e.g., player name)

        Returns:
            Cached data dict or None if not found/expired
        """
        cache_path = self.get_cache_path(key)

        with self._lock:
            if not os.path.exists(cache_path):
                return None

            stat = os.stat(cache_path)
            age_hours = (time.time() - stat.st_mtime) / 3600

            if age_hours >= self.max_age_hours:
                return None

            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return None

    def set(self, key, data):
        """Save data to cache.

        Args:
            key: Cache key
            data: Data to cache (must be JSON serializable)
        """
        cache_path = self.get_cache_path(key)

        with self._lock:
            try:
                with open(cache_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            except:
                pass

    def delete(self, key):
        """Delete cached data for a given key.

        Args:
            key: Cache key
        """
        cache_path = self.get_cache_path(key)

        with self._lock:
            if os.path.exists(cache_path):
                try:
                    os.remove(cache_path)
                except:
                    pass

    def clear_expired(self):
        """Remove all expired cache files."""
        with self._lock:
            if not os.path.exists(self.cache_dir):
                return

            now = time.time()
            for filename in os.listdir(self.cache_dir):
                if not filename.endswith('.json'):
                    continue
                filepath = os.path.join(self.cache_dir, filename)
                try:
                    stat = os.stat(filepath)
                    age_hours = (now - stat.st_mtime) / 3600
                    if age_hours >= self.max_age_hours:
                        os.remove(filepath)
                except:
                    pass
