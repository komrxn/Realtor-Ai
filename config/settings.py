"""
Configuration settings for AI Real Estate Bot
"""
import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


@dataclass
class Config:
    """Application configuration"""
    
    # Telegram
    API_ID: str = os.getenv("API_ID", "")
    API_HASH: str = os.getenv("API_HASH", "")
    SESSION_NAME: str = os.getenv("SESSION_NAME", "realtor_bot")
    
    # Supabase
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "https://qyvioztatmdxkyblwyve.supabase.co")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
    
    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    MODEL: str = os.getenv("MODEL", "gpt-4o-mini")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    
    # Bot behavior
    COMPLEXES_PER_BATCH: int = int(os.getenv("COMPLEXES_PER_BATCH", "3"))
    MAX_RENDERS_PER_COMPLEX: int = int(os.getenv("MAX_RENDERS_PER_COMPLEX", "5"))
    MAX_COMPLETION_TOKENS: int = int(os.getenv("MAX_COMPLETION_TOKENS", "1500"))
    
    # RAG settings
    SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.7"))
    TOP_K_RESULTS: int = int(os.getenv("TOP_K_RESULTS", "10"))

    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    REDIS_ENABLED: bool = os.getenv("REDIS_ENABLED", "false").lower() in ("1", "true", "yes")
    
    def validate(self):
        """Validate that all required settings are present"""
        required_fields = {
            "API_ID": self.API_ID,
            "API_HASH": self.API_HASH,
            "SUPABASE_KEY": self.SUPABASE_KEY,
            "OPENAI_API_KEY": self.OPENAI_API_KEY,
        }
        
        missing = [name for name, value in required_fields.items() if not value]
        
        if missing:
            raise ValueError(
                f"Missing required environment variables: {', '.join(missing)}\n"
                f"Please check your .env file"
            )


config = Config()

# Validate on import
try:
    config.validate()
except ValueError as e:
    print(f"⚠️  Configuration Error: {e}")
    print("Please create .env file with required variables (see .env.example)")