"""
Twitter/X API integration for posting tweets.
Handles authentication, posting, and error recovery.
"""

import tweepy
import logging
from typing import Dict, Any, Optional
from config.settings import TwitterConfig

logger = logging.getLogger(__name__)

class TwitterPoster:
    """Manages Twitter/X API interactions"""
    
    def __init__(self):
        """Initialize Twitter client with OAuth 1.0a credentials"""
        if not TwitterConfig.is_configured():
            raise ValueError("Twitter credentials not properly configured")
        
        self.client = tweepy.Client(
            bearer_token=TwitterConfig.BEARER_TOKEN,
            consumer_key=TwitterConfig.API_KEY,
            consumer_secret=TwitterConfig.API_SECRET,
            access_token=TwitterConfig.ACCESS_TOKEN,
            access_token_secret=TwitterConfig.ACCESS_TOKEN_SECRET,
            wait_on_rate_limit=True  # Respect rate limits automatically
        )
        
        # Verify credentials work
        self._verify_credentials()
    
    def _verify_credentials(self) -> bool:
        """
        Verify that the credentials work by fetching account info.
        Raises exception if verification fails.
        """
        try:
            me = self.client.get_me()
            if me and me.data:
                logger.info(f"Authenticated as: @{me.data.username}")
                return True
            else:
                raise ValueError("Could not verify Twitter credentials")
        except Exception as e:
            logger.error(f"Twitter authentication failed: {e}")
            raise
    
    def post_tweet(self, text: str) -> Dict[str, Any]:
        """
        Post a tweet to X/Twitter.
        
        Args:
            text: The tweet text (should be under 280 characters)
            
        Returns:
            Dictionary with tweet ID and URL
            
        Raises:
            Exception if posting fails
        """
        # Validate tweet length
        if len(text) > 280:
            logger.warning(f"Tweet is {len(text)} characters, truncating to 280")
            text = text[:277] + "..."
        
        try:
            logger.info(f"Posting tweet: {text[:50]}...")
            response = self.client.create_tweet(text=text)
            
            if response and response.data:
                tweet_id = response.data['id']
                logger.info(f"Successfully posted tweet ID: {tweet_id}")
                
                # Create tweet URL (username might not be available here)
                return {
                    "id": tweet_id,
                    "text": text,
                    "url": f"https://twitter.com/i/web/status/{tweet_id}"
                }
            else:
                raise ValueError("No response data from Twitter API")
                
        except tweepy.TweepyException as e:
            logger.error(f"Twitter API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error posting tweet: {e}")
            raise
    
    def post_with_retry(self, text: str, max_retries: int = 3) -> Dict[str, Any]:
        """
        Post a tweet with retry logic for transient failures.
        
        Args:
            text: Tweet text to post
            max_retries: Number of retry attempts
            
        Returns:
            Tweet response dictionary
        """
        import time
        
        for attempt in range(max_retries):
            try:
                return self.post_tweet(text)
            except Exception as e:
                logger.warning(f"Post attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    # Exponential backoff: 2^attempt seconds
                    wait_time = 2 ** attempt
                    logger.info(f"Waiting {wait_time} seconds before retry...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"All {max_retries} post attempts failed")
                    raise
    
    def get_last_tweet(self) -> Optional[Dict[str, Any]]:
        """
        Fetch the most recent tweet from the account.
        Useful for checking if today's haiku already posted.
        """
        try:
            me = self.client.get_me()
            if not me or not me.data:
                return None
            
            tweets = self.client.get_users_tweets(
                id=me.data.id,
                max_results=5,
                exclude=['retweets', 'replies']
            )
            
            if tweets and tweets.data:
                latest = tweets.data[0]
                return {
                    "id": latest.id,
                    "text": latest.text,
                    "created_at": latest.created_at if hasattr(latest, 'created_at') else None
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to fetch last tweet: {e}")
            return None