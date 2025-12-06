"""
Pydantic models for API request/response validation
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class ChatRequest(BaseModel):
    """Request model for sending a chat message"""
    message: str = Field(..., min_length=1, description="The user's message")
    session_id: str = Field(default="default", description="Session identifier")


class ChatResponse(BaseModel):
    """Response model for chat messages"""
    success: bool
    response: str
    is_command: bool = False
    command_type: Optional[str] = None
    should_exit: bool = False
    should_clear: bool = False
    persona: Optional[str] = None
    history_length: Optional[int] = None
    error_type: Optional[str] = None


class MessageHistory(BaseModel):
    """Model for a single message in history"""
    role: str
    content: str


class SessionInfo(BaseModel):
    """Model for session information"""
    session_id: str
    persona: Dict[str, str]
    config: Dict[str, Any]
    history_length: int
    history: List[MessageHistory]


class PersonaInfo(BaseModel):
    """Model for persona information"""
    id: str
    name: str
    description: str
    icon: str


class PersonaListResponse(BaseModel):
    """Response model for listing personas"""
    personas: List[PersonaInfo]


class PersonaRequest(BaseModel):
    """Request model for setting persona"""
    session_id: str = Field(default="default", description="Session identifier")
    persona_id: str = Field(..., description="ID of the persona to set")


class ConfigRequest(BaseModel):
    """Request model for updating configuration"""
    session_id: str = Field(default="default", description="Session identifier")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Temperature for response generation")
    max_tokens: Optional[int] = Field(None, ge=1, le=8192, description="Maximum output tokens")
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0, description="Top-p sampling parameter")
    top_k: Optional[int] = Field(None, ge=1, le=100, description="Top-k sampling parameter")
    persona_id: Optional[str] = Field(None, description="Persona ID to use")


class ConfigResponse(BaseModel):
    """Response model for configuration"""
    success: bool
    session_id: str
    temperature: float
    max_tokens: int
    top_p: float
    top_k: int
    persona_id: str
    persona_name: str


class ClearRequest(BaseModel):
    """Request model for clearing session"""
    session_id: str = Field(default="default", description="Session identifier")


class ClearResponse(BaseModel):
    """Response model for clear operation"""
    success: bool
    message: str


class HealthResponse(BaseModel):
    """Response model for health check"""
    status: str
    model: str
    api_configured: bool
