"""
Core Gemini Chatbot implementation
Handles conversation management, API communication, and response generation
"""

import google.generativeai as genai
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
import logging

from config import config
from .personas import Persona, get_persona, PERSONAS
from .commands import CommandHandler, CommandResult
from .safety import SafetyConfig, default_safety_config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class Message:
    """Represents a chat message"""
    role: str  # "user" or "model"
    content: str


@dataclass
class ChatSession:
    """Represents a chat session with history and configuration"""
    session_id: str
    history: List[Message] = field(default_factory=list)
    persona_id: str = "default"
    temperature: float = 0.7
    max_tokens: int = 2048
    top_p: float = 0.95
    top_k: int = 40
    
    def to_gemini_history(self) -> List[Dict]:
        """Convert history to Gemini API format"""
        return [
            {"role": msg.role, "parts": [msg.content]}
            for msg in self.history
        ]
    
    def add_message(self, role: str, content: str):
        """Add a message to history"""
        self.history.append(Message(role=role, content=content))
    
    def clear_history(self):
        """Clear conversation history"""
        self.history = []


class GeminiChatbot:
    """
    Main chatbot class that interfaces with Gemini API
    Handles conversation management, command processing, and response generation
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        safety_config: Optional[SafetyConfig] = None
    ):
        """
        Initialize the chatbot
        
        Args:
            api_key: Gemini API key (uses config if not provided)
            model_name: Model to use (uses config if not provided)
            safety_config: Safety settings (uses default if not provided)
        """
        self.api_key = api_key or config.GEMINI_API_KEY
        self.model_name = model_name or config.GEMINI_MODEL
        self.safety_config = safety_config or default_safety_config
        
        # Initialize Gemini
        self._initialize_client()
        
        # Active sessions storage
        self.sessions: Dict[str, ChatSession] = {}
        
        # Command handler
        self.command_handler = CommandHandler
    
    def _initialize_client(self):
        """Initialize the Gemini API client"""
        if not self.api_key or self.api_key == "your_api_key_here":
            logger.warning("No valid API key configured. Set GEMINI_API_KEY environment variable.")
            self.model = None
            return
            
        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel(
                model_name=self.model_name,
                safety_settings=self.safety_config.to_gemini_settings()
            )
            logger.info(f"Initialized Gemini model: {self.model_name}")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            self.model = None
    
    def create_session(
        self,
        session_id: str,
        persona_id: str = "default",
        **config_overrides
    ) -> ChatSession:
        """
        Create a new chat session
        
        Args:
            session_id: Unique identifier for the session
            persona_id: ID of the persona to use
            **config_overrides: Override default generation config
            
        Returns:
            The created ChatSession
        """
        session = ChatSession(
            session_id=session_id,
            persona_id=persona_id,
            temperature=config_overrides.get("temperature", config.DEFAULT_TEMPERATURE),
            max_tokens=config_overrides.get("max_tokens", config.DEFAULT_MAX_TOKENS),
            top_p=config_overrides.get("top_p", config.DEFAULT_TOP_P),
            top_k=config_overrides.get("top_k", config.DEFAULT_TOP_K),
        )
        self.sessions[session_id] = session
        logger.info(f"Created session {session_id} with persona {persona_id}")
        return session
    
    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """Get an existing session by ID"""
        return self.sessions.get(session_id)
    
    def get_or_create_session(self, session_id: str, **kwargs) -> ChatSession:
        """Get existing session or create new one"""
        if session_id in self.sessions:
            return self.sessions[session_id]
        return self.create_session(session_id, **kwargs)
    
    def _validate_input(self, user_input: str) -> Optional[str]:
        """
        Validate user input
        
        Returns:
            Error message if invalid, None if valid
        """
        if not user_input or not user_input.strip():
            return SafetyConfig.EMPTY_INPUT_MESSAGE
        return None
    
    async def send_message(
        self,
        session_id: str,
        user_input: str
    ) -> Dict[str, Any]:
        """
        Send a message and get a response
        
        Args:
            session_id: Session identifier
            user_input: User's message
            
        Returns:
            Dict with response details
        """
        # Validate input
        validation_error = self._validate_input(user_input)
        if validation_error:
            return {
                "success": False,
                "response": validation_error,
                "is_command": False,
                "error_type": "validation"
            }
        
        # Check for commands
        command_result = self.command_handler.process(user_input)
        if command_result.is_command:
            if command_result.should_clear:
                session = self.get_session(session_id)
                if session:
                    session.clear_history()
            
            return {
                "success": True,
                "response": command_result.response,
                "is_command": True,
                "command_type": command_result.command_type.value,
                "should_exit": command_result.should_exit,
                "should_clear": command_result.should_clear
            }
        
        # Get or create session
        session = self.get_or_create_session(session_id)
        
        # Check if model is initialized
        if not self.model:
            return {
                "success": False,
                "response": "⚠️ Chatbot is not configured. Please set your GEMINI_API_KEY in the .env file.",
                "is_command": False,
                "error_type": "configuration"
            }
        
        try:
            # Get persona system prompt
            persona = get_persona(session.persona_id)
            
            # Build the chat with history
            chat = self.model.start_chat(history=session.to_gemini_history())
            
            # Generate response with persona context
            if not session.history:
                # First message - include persona context
                full_prompt = f"{persona.system_prompt}\n\nUser: {user_input}"
            else:
                full_prompt = user_input
            
            # Configure generation parameters
            generation_config = genai.types.GenerationConfig(
                temperature=session.temperature,
                max_output_tokens=session.max_tokens,
                top_p=session.top_p,
                top_k=session.top_k,
            )
            
            # Send message
            response = chat.send_message(
                full_prompt,
                generation_config=generation_config
            )
            
            # Extract response text
            response_text = response.text
            
            # Update history
            session.add_message("user", user_input)
            session.add_message("model", response_text)
            
            return {
                "success": True,
                "response": response_text,
                "is_command": False,
                "persona": persona.name,
                "history_length": len(session.history)
            }
            
        except genai.types.BlockedPromptException:
            logger.warning(f"Blocked prompt in session {session_id}")
            return {
                "success": False,
                "response": SafetyConfig.BLOCKED_CONTENT_MESSAGE,
                "is_command": False,
                "error_type": "blocked"
            }
        except genai.types.StopCandidateException:
            logger.warning(f"Stop candidate exception in session {session_id}")
            return {
                "success": False,
                "response": SafetyConfig.BLOCKED_CONTENT_MESSAGE,
                "is_command": False,
                "error_type": "blocked"
            }
        except ConnectionError as e:
            logger.error(f"Network error: {e}")
            return {
                "success": False,
                "response": SafetyConfig.NETWORK_ERROR_MESSAGE,
                "is_command": False,
                "error_type": "network"
            }
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return {
                "success": False,
                "response": SafetyConfig.API_ERROR_MESSAGE,
                "is_command": False,
                "error_type": "api"
            }
    
    def update_session_config(
        self,
        session_id: str,
        **config_updates
    ) -> bool:
        """
        Update session configuration
        
        Args:
            session_id: Session to update
            **config_updates: Configuration updates
            
        Returns:
            True if successful
        """
        session = self.get_session(session_id)
        if not session:
            return False
        
        if "persona_id" in config_updates:
            session.persona_id = config_updates["persona_id"]
        if "temperature" in config_updates:
            session.temperature = config_updates["temperature"]
        if "max_tokens" in config_updates:
            session.max_tokens = config_updates["max_tokens"]
        if "top_p" in config_updates:
            session.top_p = config_updates["top_p"]
        if "top_k" in config_updates:
            session.top_k = config_updates["top_k"]
        
        return True
    
    def get_session_info(self, session_id: str) -> Optional[Dict]:
        """Get information about a session"""
        session = self.get_session(session_id)
        if not session:
            return None
        
        persona = get_persona(session.persona_id)
        return {
            "session_id": session.session_id,
            "persona": {
                "id": persona.id,
                "name": persona.name,
                "icon": persona.icon
            },
            "config": {
                "temperature": session.temperature,
                "max_tokens": session.max_tokens,
                "top_p": session.top_p,
                "top_k": session.top_k
            },
            "history_length": len(session.history),
            "history": [
                {"role": m.role, "content": m.content}
                for m in session.history
            ]
        }
    
    def clear_session(self, session_id: str) -> bool:
        """Clear session history"""
        session = self.get_session(session_id)
        if session:
            session.clear_history()
            return True
        return False
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session entirely"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False


# Create singleton chatbot instance
chatbot = GeminiChatbot()
