"""
Cache management utilities for NBA Job Review.

This module provides a thread-safe file-based caching system for storing
and retrieving scraped NBA data. The cache uses JSON files stored in a
designated cache directory, with automatic expiration based on file age.

Cache Design:
    - Each cache entry is stored as a separate JSON file
    - Cache keys are hashed with MD5 to create safe filenames
    - File modification time (mtime) is used to track entry age
    - Thread-safe operations using a reentrant lock

Data Flow:
    1. Before fetching fresh data, check if valid cached entry exists
    2. If cache hit and not expired, return cached data immediately
    3. If cache miss or expired, fetch fresh data and store in cache
    4. Optionally run clear_expired() periodically to remove old entries

Note: This is a simple disk-based cache. For production use with multiple
      processes or distributed systems, consider Redis or Memcached.
"""
import os
import json
import time
import hashlib
from threading import Lock

class CacheManager:
    """Thread-safe cache manager for player data.

    Provides get/set/delete operations for cached JSON data with automatic
    expiration based on configurable maximum age. Uses MD5 hashing to
    convert cache keys into safe filenames.

    Thread Safety:
        All public methods (_get_cache_path, get, set, delete, clear_expired)
        are protected by a reentrant lock (self._lock) to ensure safe access
        from multiple threads simultaneously.

    Cache File Format:
        - Location: {cache_dir}/{md5_hash}.json
        - Format: JSON with any serializable Python object as root value
        - Encoding: UTF-8 with ensure_ascii=False for international text

    Example Usage:
        cache = CacheManager('./data/cache', max_age_hours=168)
        data = cache.get('player_name')
        if data is None:
            data = fetch_from_server('player_name')
            cache.set('player_name', data)
    """

    def __init__(self, cache_dir, max_age_hours=168):
        """Initialize cache manager.

        Args:
            cache_dir: Directory path to store cache files. Created if not exists.
            max_age_hours: Maximum age of cache entries in hours before expiration.
                          Default: 168 (7 days). Set to 0 to disable expiration.
        """
        self.cache_dir = cache_dir
        self.max_age_hours = max_age_hours
        self._lock = Lock()
        # Ensure cache directory exists
        os.makedirs(cache_dir, exist_ok=True)

    def get_cache_path(self, key):
        """Get the cache file path for a given cache key.

        Converts the cache key to an MD5 hash and constructs the full file path.
        This keeps cache keys human-readable while ensuring safe filenames.

        Args:
            key: Cache key string (e.g., player name, URL, or any identifier)

        Returns:
            Absolute path to the cache file: {cache_dir}/{md5_hash}.json
        """
        cache_key = hashlib.md5(key.encode()).hexdigest()
        return os.path.join(self.cache_dir, f"{cache_key}.json")

    def get(self, key):
        """Get cached data if exists and not expired.

        Checks both existence and age of the cache entry before returning.
        Uses file modification time (st_mtime) to determine entry age.

        Args:
            key: Cache key (e.g., player name, URL, or unique identifier)

        Returns:
            Cached data as deserialized Python object (dict, list, etc.)
            None if:
                - Cache file does not exist
                - Cache entry has exceeded max_age_hours
                - File is corrupted or contains invalid JSON
        """
        cache_path = self.get_cache_path(key)

        with self._lock:
            # Check if cache file exists
            if not os.path.exists(cache_path):
                return None

            # Check if cache entry has expired based on file mtime
            stat = os.stat(cache_path)
            age_hours = (time.time() - stat.st_mtime) / 3600

            if age_hours >= self.max_age_hours:
                return None

            # Attempt to read and parse cached JSON
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                # Return None if file is corrupted or contains invalid JSON
                return None

    def set(self, key, data):
        """Save data to cache.

        Serializes the data to JSON and writes to the cache file.
        Silently fails if serialization or file write fails.

        Args:
            key: Cache key (used to generate filename via MD5 hash)
            data: Python object to cache (must be JSON serializable)
                 Common types: dict, list, str, int, float, bool, None
        """
        cache_path = self.get_cache_path(key)

        with self._lock:
            try:
                # Write JSON with indentation for human readability
                # ensure_ascii=False preserves Unicode characters (Chinese names, etc.)
                with open(cache_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            except:
                # Silently ignore write failures
                pass

    def delete(self, key):
        """Delete cached data for a given key.

        Removes the cache file if it exists. Does nothing if no cache entry
        exists for the given key.

        Args:
            key: Cache key identifying the entry to delete
        """
        cache_path = self.get_cache_path(key)

        with self._lock:
            if os.path.exists(cache_path):
                try:
                    os.remove(cache_path)
                except:
                    # Silently ignore deletion failures
                    pass

    def clear_expired(self):
        """Remove all expired cache files.

        Iterates through all .json files in the cache directory and removes
        any that have exceeded the maximum age threshold based on file mtime.

        Use Cases:
            - Periodic maintenance task to reclaim disk space
            - Called by a scheduled job (e.g., daily cron)
            - Before/during application startup to ensure clean cache
        """
        with self._lock:
            if not os.path.exists(self.cache_dir):
                return

            now = time.time()
            for filename in os.listdir(self.cache_dir):
                # Only process JSON cache files
                if not filename.endswith('.json'):
                    continue
                filepath = os.path.join(self.cache_dir, filename)
                try:
                    stat = os.stat(filepath)
                    age_hours = (now - stat.st_mtime) / 3600
                    if age_hours >= self.max_age_hours:
                        os.remove(filepath)
                except:
                    # Silently ignore errors for individual files
                    pass
