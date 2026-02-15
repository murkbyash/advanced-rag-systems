"""
Cache Module using FakeRedis
In-memory caching for query results
"""
import json
import hashlib
from typing import Optional, Any
import fakeredis
import logging

from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CacheManager:
    """In-memory cache manager using FakeRedis"""
    
    def __init__(self):
        """Initialize cache manager"""
        self.redis_client = fakeredis.FakeRedis(decode_responses=True)
        self.ttl = settings.CACHE_TTL_SECONDS
        logger.info("Cache manager initialized (in-memory)")
    
    def _generate_key(self, query: str, k: int = 5) -> str:
        """
        Generate cache key from query
        
        Args:
            query: Search query
            k: Number of results
            
        Returns:
            Cache key (hash)
        """
        key_string = f"{query}:{k}"
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def get(self, query: str, k: int = 5) -> Optional[dict]:
        """
        Get cached result
        
        Args:
            query: Search query
            k: Number of results
            
        Returns:
            Cached result or None
        """
        cache_key = self._generate_key(query, k)
        
        try:
            cached_data = self.redis_client.get(cache_key)
            
            if cached_data:
                logger.info(f"Cache HIT for query: '{query[:50]}...'")
                return json.loads(cached_data)
            else:
                logger.info(f"Cache MISS for query: '{query[:50]}...'")
                return None
                
        except Exception as e:
            logger.error(f"Cache get error: {str(e)}")
            return None
    
    def set(self, query: str, result: dict, k: int = 5) -> bool:
        """
        Cache a result
        
        Args:
            query: Search query
            result: Result to cache
            k: Number of results
            
        Returns:
            Success status
        """
        cache_key = self._generate_key(query, k)
        
        try:
            self.redis_client.setex(
                cache_key,
                self.ttl,
                json.dumps(result)
            )
            logger.info(f"Cached result for query: '{query[:50]}...'")
            return True
            
        except Exception as e:
            logger.error(f"Cache set error: {str(e)}")
            return False
    
    def clear(self) -> bool:
        """Clear all cache"""
        try:
            self.redis_client.flushall()
            logger.info("Cache cleared")
            return True
        except Exception as e:
            logger.error(f"Cache clear error: {str(e)}")
            return False
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        stats = {
            "total_keys": 0,
            "used_memory": "N/A",
            "ttl_seconds": self.ttl
        }
        try:
            stats["total_keys"] = self.redis_client.dbsize()
            info = self.redis_client.info()
            stats["used_memory"] = info.get("used_memory_human", "N/A")
        except Exception as e:
            logger.error(f"Error getting cache stats: {str(e)}")
        return stats
