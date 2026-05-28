"""
Persistent storage for tracking posted haikus.
Prevents duplicate posts and maintains history.
"""

import json
import os
from datetime import datetime, date
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class HaikuStorage:
    """Manages persistent storage of posted haikus"""
    
    def __init__(self, storage_file: str = "data/posted_haikus.json"):
        """
        Initialize storage with a JSON file.
        
        Args:
            storage_file: Path to JSON storage file
        """
        self.storage_file = storage_file
        self.data = self._load()
    
    def _load(self) -> Dict:
        """Load data from JSON file, create if doesn't exist"""
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.storage_file), exist_ok=True)
        
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.error(f"Error loading storage: {e}")
                return self._get_empty_structure()
        else:
            logger.info(f"No existing storage found, creating new at {self.storage_file}")
            return self._get_empty_structure()
    
    def _get_empty_structure(self) -> Dict:
        """Return empty storage structure"""
        return {
            "posted_haikus": [],
            "last_post_date": None,
            "total_posts": 0,
            "topics_used": {}
        }
    
    def _save(self) -> None:
        """Save current data to JSON file"""
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            logger.debug(f"Storage saved to {self.storage_file}")
        except IOError as e:
            logger.error(f"Error saving storage: {e}")
            raise
    
    def has_posted_today(self) -> bool:
        """Check if a haiku has already been posted today"""
        last_date = self.data.get("last_post_date")
        if not last_date:
            return False
        
        today = date.today().isoformat()
        return last_date == today
    
    def is_duplicate(self, haiku_text: str) -> bool:
        """Check if this exact haiku has been posted before"""
        # Normalize text for comparison (strip whitespace, lowercase)
        normalized_new = haiku_text.strip().lower()
        
        for posted in self.data.get("posted_haikus", []):
            normalized_old = posted.get("text", "").strip().lower()
            if normalized_new == normalized_old:
                return True
        
        return False
    
    def save_haiku(self, haiku: str, topic: str, tweet_id: str = None) -> None:
        """
        Save a posted haiku to storage.
        
        Args:
            haiku: The haiku text
            topic: Topic used for generation
            tweet_id: Twitter/X tweet ID (optional)
        """
        entry = {
            "text": haiku,
            "topic": topic,
            "date": date.today().isoformat(),
            "timestamp": datetime.now().isoformat(),
            "tweet_id": tweet_id
        }
        
        self.data["posted_haikus"].append(entry)
        self.data["last_post_date"] = date.today().isoformat()
        self.data["total_posts"] = len(self.data["posted_haikus"])
        
        # Update topic usage count
        self.data["topics_used"][topic] = self.data["topics_used"].get(topic, 0) + 1
        
        self._save()
        logger.info(f"Saved haiku to storage (total posts: {self.data['total_posts']})")
    
    def get_statistics(self) -> Dict:
        """Get statistics about posted haikus"""
        return {
            "total_posts": self.data["total_posts"],
            "last_post_date": self.data.get("last_post_date"),
            "topics_used": self.data.get("topics_used", {}),
            "unique_topics": len(self.data.get("topics_used", {}))
        }
    
    def get_recent_haikus(self, limit: int = 10) -> List[Dict]:
        """Get the most recent haikus"""
        return self.data.get("posted_haikus", [])[-limit:]
    
    def clear_storage(self, confirm: bool = False) -> None:
        """
        Clear all stored data (useful for testing).
        Warning: This is destructive!
        """
        if confirm:
            self.data = self._get_empty_structure()
            self._save()
            logger.warning("Storage has been cleared")
        else:
            logger.warning("Clear storage called without confirmation - ignoring")