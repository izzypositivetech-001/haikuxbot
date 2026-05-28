"""
AI-powered haiku generation using OpenAI API.
Handles prompt engineering, API calls, and format validation.
"""

import openai
import re
from typing import Optional, List
from config.settings import OpenAIConfig, BotConfig
import logging

logger = logging.getLogger(__name__)

class HaikuGenerator:
    """Generates haikus using OpenAI's GPT models"""
    
    def __init__(self):
        """Initialize the generator with OpenAI API key"""
        if not OpenAIConfig.API_KEY:
            raise ValueError("OpenAI API key not found in environment variables")
        
        self.client = openai.OpenAI(api_key=OpenAIConfig.API_KEY)
        self.model = OpenAIConfig.MODEL
        self.temperature = OpenAIConfig.TEMPERATURE
        self.max_tokens = OpenAIConfig.MAX_TOKENS
        
    def _count_syllables(self, text: str) -> int:
        """
        Rough syllable counter for English text.
        Note: This is a simplified heuristic, not 100% accurate.
        """
        text = text.lower()
        # Remove punctuation
        text = re.sub(r'[^\w\s]', '', text)
        
        # Count vowel groups as syllable indicators
        vowels = 'aeiouy'
        count = 0
        prev_char_was_vowel = False
        
        for char in text:
            is_vowel = char in vowels
            if is_vowel and not prev_char_was_vowel:
                count += 1
            prev_char_was_vowel = is_vowel
        
        # Adjust for silent e at word endings (basic)
        words = text.split()
        for word in words:
            if word.endswith('e') and len(word) > 3:
                count -= 1
        
        return max(1, count)  # At least 1 syllable per line
    
    def _validate_haiku_format(self, haiku: str) -> bool:
        """
        Validates that the haiku follows 5-7-5 syllable pattern.
        Returns True if valid, False otherwise.
        """
        lines = [line.strip() for line in haiku.strip().split('\n') if line.strip()]
        
        # Haiku should have exactly 3 lines
        if len(lines) != 3:
            logger.warning(f"Haiku has {len(lines)} lines, expected 3")
            return False
        
        # Check syllable counts
        syllable_counts = [self._count_syllables(line) for line in lines]
        expected = [5, 7, 5]
        
        for i, (actual, expected_count) in enumerate(zip(syllable_counts, expected)):
            # Allow ±1 syllable flexibility (haikus can be flexible in English)
            if abs(actual - expected_count) > 1:
                logger.warning(f"Line {i+1} has {actual} syllables, expected ~{expected_count}")
                return False
        
        return True
    
    def generate_haiku(self, topic: Optional[str] = None) -> dict:
        """
        Generate a haiku using OpenAI API.
        
        Args:
            topic: Optional topic for the haiku (e.g., 'nature', 'technology')
            
        Returns:
            Dictionary with 'haiku' (text) and 'topic' used
        """
        if topic is None:
            import random
            topic = random.choice(BotConfig.TOPICS)
        
        system_prompt = """You are a master haiku poet. Create original, meaningful haikus in English following the 5-7-5 syllable pattern (5 syllables first line, 7 second, 5 third). 
        Be creative, evoke imagery and emotion. Respond with ONLY the haiku text, three lines, no explanations or extra text."""
        
        user_prompt = f"Write a haiku about {topic}. Focus on vivid imagery and the essence of the subject."
        
        for attempt in range(BotConfig.MAX_RETRIES):
            try:
                logger.info(f"Generating haiku on topic: {topic} (attempt {attempt + 1})")
                
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=self.temperature,
                    max_tokens=self.max_tokens
                )
                
                haiku = response.choices[0].message.content.strip()
                logger.debug(f"Raw generated haiku:\n{haiku}")
                
                # Validate format if required
                if BotConfig.REQUIRE_575_FORMAT:
                    if not self._validate_haiku_format(haiku):
                        logger.warning(f"Haiku failed validation, retrying...")
                        continue
                
                logger.info("Successfully generated valid haiku")
                return {
                    "haiku": haiku,
                    "topic": topic,
                    "model": self.model
                }
                
            except Exception as e:
                logger.error(f"Error generating haiku (attempt {attempt + 1}): {e}")
                if attempt == BotConfig.MAX_RETRIES - 1:
                    raise
        
        raise RuntimeError(f"Failed to generate valid haiku after {BotConfig.MAX_RETRIES} attempts")
    
    def generate_with_variety(self) -> dict:
        """
        Generate a haiku with some randomness in style.
        Allows for more diverse outputs over time.
        """
        import random
        
        # Occasionally use more creative temperature
        original_temp = self.temperature
        if random.random() < 0.3:  # 30% of the time
            self.temperature = min(1.2, self.temperature + 0.2)
            logger.debug(f"Using higher temperature: {self.temperature}")
        
        # Add style modifiers to prompt sometimes
        styles = ["peaceful", "melancholy", "joyful", "mysterious", "wonder"]
        if random.random() < 0.4:
            style = random.choice(styles)
            logger.debug(f"Adding style modifier: {style}")
        
        result = self.generate_haiku()
        
        # Restore original temperature
        self.temperature = original_temp
        
        return result