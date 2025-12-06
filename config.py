"""
Configuration module for Gemini Chatbot
Loads environment variables and provides application settings
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration loaded from environment variables"""
    
    # API Configuration
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    
    # Default Response Parameters
    DEFAULT_TEMPERATURE: float = float(os.getenv("DEFAULT_TEMPERATURE", "0.7"))
    DEFAULT_MAX_TOKENS: int = int(os.getenv("DEFAULT_MAX_TOKENS", "2048"))
    DEFAULT_TOP_P: float = float(os.getenv("DEFAULT_TOP_P", "0.95"))
    DEFAULT_TOP_K: int = int(os.getenv("DEFAULT_TOP_K", "40"))
    
    @classmethod
    def validate(cls) -> bool:
        """Validate that required configuration is present"""
        if not cls.GEMINI_API_KEY or cls.GEMINI_API_KEY == "your_api_key_here":
            return False
        return True
    
    @classmethod
    def get_generation_config(cls, **overrides) -> dict:
        """Get generation config with optional overrides"""
        config = {
            "temperature": overrides.get("temperature", cls.DEFAULT_TEMPERATURE),
            "max_output_tokens": overrides.get("max_tokens", cls.DEFAULT_MAX_TOKENS),
            "top_p": overrides.get("top_p", cls.DEFAULT_TOP_P),
            "top_k": overrides.get("top_k", cls.DEFAULT_TOP_K),
        }
        return config


# Create singleton config instance
config = Config()
