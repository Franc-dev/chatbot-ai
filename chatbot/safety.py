"""
Safety settings configuration for the Gemini chatbot
Controls content filtering and safety thresholds
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
from enum import Enum


class HarmCategory(Enum):
    """Categories of potentially harmful content"""
    HARASSMENT = "HARM_CATEGORY_HARASSMENT"
    HATE_SPEECH = "HARM_CATEGORY_HATE_SPEECH"
    SEXUALLY_EXPLICIT = "HARM_CATEGORY_SEXUALLY_EXPLICIT"
    DANGEROUS_CONTENT = "HARM_CATEGORY_DANGEROUS_CONTENT"


class BlockThreshold(Enum):
    """Threshold levels for blocking content"""
    BLOCK_NONE = "BLOCK_NONE"
    BLOCK_ONLY_HIGH = "BLOCK_ONLY_HIGH"
    BLOCK_MEDIUM_AND_ABOVE = "BLOCK_MEDIUM_AND_ABOVE"
    BLOCK_LOW_AND_ABOVE = "BLOCK_LOW_AND_ABOVE"


@dataclass
class SafetyConfig:
    """Configuration for safety settings"""
    
    harassment_threshold: BlockThreshold = BlockThreshold.BLOCK_MEDIUM_AND_ABOVE
    hate_speech_threshold: BlockThreshold = BlockThreshold.BLOCK_MEDIUM_AND_ABOVE
    sexually_explicit_threshold: BlockThreshold = BlockThreshold.BLOCK_MEDIUM_AND_ABOVE
    dangerous_content_threshold: BlockThreshold = BlockThreshold.BLOCK_MEDIUM_AND_ABOVE
    
    # Fallback messages
    BLOCKED_CONTENT_MESSAGE = (
        "⚠️ I'm unable to respond to that request as it may involve "
        "content that goes against my safety guidelines. "
        "Please try rephrasing your question or ask about something else."
    )
    
    API_ERROR_MESSAGE = (
        "❌ Sorry, I encountered an error while processing your request. "
        "Please try again in a moment."
    )
    
    NETWORK_ERROR_MESSAGE = (
        "🌐 I'm having trouble connecting to my servers. "
        "Please check your internet connection and try again."
    )
    
    EMPTY_INPUT_MESSAGE = (
        "💭 It looks like you sent an empty message. "
        "Please type something for me to respond to!"
    )
    
    def to_gemini_settings(self) -> List[Dict]:
        """Convert to Gemini API safety settings format"""
        return [
            {
                "category": HarmCategory.HARASSMENT.value,
                "threshold": self.harassment_threshold.value
            },
            {
                "category": HarmCategory.HATE_SPEECH.value,
                "threshold": self.hate_speech_threshold.value
            },
            {
                "category": HarmCategory.SEXUALLY_EXPLICIT.value,
                "threshold": self.sexually_explicit_threshold.value
            },
            {
                "category": HarmCategory.DANGEROUS_CONTENT.value,
                "threshold": self.dangerous_content_threshold.value
            },
        ]
    
    @classmethod
    def get_fallback_message(cls, error_type: str = "general") -> str:
        """Get appropriate fallback message based on error type"""
        messages = {
            "blocked": cls.BLOCKED_CONTENT_MESSAGE,
            "api": cls.API_ERROR_MESSAGE,
            "network": cls.NETWORK_ERROR_MESSAGE,
            "empty": cls.EMPTY_INPUT_MESSAGE,
            "general": cls.API_ERROR_MESSAGE,
        }
        return messages.get(error_type, cls.API_ERROR_MESSAGE)


# Default safety configuration
default_safety_config = SafetyConfig()
