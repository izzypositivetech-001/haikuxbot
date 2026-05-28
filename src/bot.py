"""
Main bot orchestrator - coordinates haiku generation and posting.
This is the entry point for the daily bot execution.
"""

import logging
import sys
import os
from datetime import datetime
from typing import Dict, Any

# Add parent directory to path to allow imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import BotConfig
from src.haiku_generator import HaikuGenerator
from src.twitter_poster import TwitterPoster
from src.storage import HaikuStorage

def setup_logging():
    """Configure logging for the bot"""
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.dirname(BotConfig.LOG_FILE), exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, BotConfig.LOG_LEVEL),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(BotConfig.LOG_FILE),
            logging.StreamHandler()  # Also print to console
        ]
    )
    
    # Suppress overly verbose libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)

def run_bot() -> Dict[str, Any]:
    """
    Main bot execution function.
    Returns result dictionary with status and details.
    """
    logger = logging.getLogger(__name__)
    logger.info("=" * 50)
    logger.info(f"Starting Twitter Haiku Bot - {datetime.now().isoformat()}")
    
    # Validate configuration
    is_valid, errors = BotConfig.validate()
    if not is_valid:
        error_msg = f"Configuration validation failed: {', '.join(errors)}"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    # Initialize components
    storage = HaikuStorage(storage_file=BotConfig.STORAGE_FILE)
    
    # Check if already posted today
    if storage.has_posted_today():
        logger.info("Already posted a haiku today. Exiting.")
        return {
            "status": "skipped",
            "reason": "already_posted_today",
            "last_post_date": storage.data.get("last_post_date")
        }
    
    try:
        # Generate haiku
        logger.info("Generating haiku...")
        generator = HaikuGenerator()
        haiku_result = generator.generate_with_variety()
        haiku_text = haiku_result["haiku"]
        topic = haiku_result["topic"]
        
        logger.info(f"Generated haiku on topic '{topic}':\n{haiku_text}")
        
        # Check for duplicates
        if storage.is_duplicate(haiku_text):
            logger.warning("Generated haiku is a duplicate! Trying one more time...")
            haiku_result = generator.generate_haiku(topic="different " + topic)
            haiku_text = haiku_result["haiku"]
            
            if storage.is_duplicate(haiku_text):
                logger.error("Duplicate haiku again - posting anyway")
        
        # Post to Twitter
        logger.info("Posting to Twitter/X...")
        poster = TwitterPoster()
        tweet_result = poster.post_with_retry(haiku_text)
        
        logger.info(f"Successfully posted! Tweet ID: {tweet_result['id']}")
        
        # Save to storage
        storage.save_haiku(
            haiku=haiku_text,
            topic=topic,
            tweet_id=tweet_result['id']
        )
        
        # Log statistics
        stats = storage.get_statistics()
        logger.info(f"Bot completed successfully. Total posts: {stats['total_posts']}")
        
        return {
            "status": "success",
            "haiku": haiku_text,
            "topic": topic,
            "tweet_id": tweet_result['id'],
            "tweet_url": tweet_result['url'],
            "total_posts": stats['total_posts']
        }
        
    except Exception as e:
        logger.error(f"Bot execution failed: {e}", exc_info=True)
        return {
            "status": "failed",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

def main():
    """Entry point for command-line execution"""
    setup_logging()
    
    try:
        result = run_bot()
        
        # Exit with appropriate code
        if result["status"] == "success":
            print(f"\n✅ Success! Haiku posted: {result['haiku']}")
            print(f"🔗 View at: {result.get('tweet_url', 'N/A')}")
            sys.exit(0)
        elif result["status"] == "skipped":
            print(f"⏭️  Skipped: {result['reason']}")
            sys.exit(0)
        else:
            print(f"❌ Failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n🛑 Bot interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"💥 Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()