"""
Configuration management for the Twitter Haiku Bot.
Loads environment variables and provides typed settings.
"""

import os
from typing import List, Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class TwitterConfig:
    """Twitter/X API configuration"""
    API_KEY = os.getenv('TWITTER_API_KEY')
    API_SECRET = os.getenv('TWITTER_API_SECRET')
    ACCESS_TOKEN = os.getenv('TWITTER_ACCESS_TOKEN')
    ACCESS_TOKEN_SECRET = os.getenv('TWITTER_ACCESS_TOKEN_SECRET')
    BEARER_TOKEN = os.getenv('TWITTER_BEARER_TOKEN')
    
    @classmethod
    def is_configured(cls) -> bool:
        """Check if all required credentials are present"""
        return all([
            cls.API_KEY,
            cls.API_SECRET,
            cls.ACCESS_TOKEN,
            cls.ACCESS_TOKEN_SECRET,
            cls.BEARER_TOKEN
        ])

class OpenAIConfig:
    """OpenAI API configuration"""
    API_KEY = os.getenv('OPENAI_API_KEY')
    MODEL = "gpt-3.5-turbo"  # or "gpt-4-turbo-preview" for better quality
    TEMPERATURE = 0.8  # Creative but not too random
    MAX_TOKENS = 100  # Haikus are short
    
    @classmethod
    def is_configured(cls) -> bool:
        """Check if API key is present"""
        return bool(cls.API_KEY)

class BotConfig:
    """Bot behavior configuration"""
    # Parse topics from comma-separated string
    TOPICS = [t.strip() for t in os.getenv('HAIKU_TOPICS', 'nature,technology,life').split(',')]
    
    # Storage settings
    STORAGE_FILE = "data/posted_haikus.json"
    LOG_FILE = "logs/bot.log"
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    # Haiku validation
    REQUIRE_575_FORMAT = True  # Enforce syllable count
    MAX_RETRIES = 3  # Number of retries if generation fails
    
    # Scheduling
    TIMEZONE = "UTC"  # GitHub Actions runs in UTC
    
    @classmethod
    def validate(cls) -> tuple[bool, List[str]]:
        """Validate all configurations are present"""
        errors = []
        
        if not OpenAIConfig.is_configured():
            errors.append("OpenAI API key is missing")
        
        if not TwitterConfig.is_configured():
            errors.append("Twitter credentials are incomplete")
        
        if not cls.TOPICS:
            errors.append("No topics configured for haiku generation")
        
        return len(errors) == 0, errors