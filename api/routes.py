"""
FastAPI routes for the chatbot API
"""

from fastapi import APIRouter, HTTPException
from typing import Dict

from .models import (
    ChatRequest, ChatResponse,
    PersonaListResponse, PersonaInfo, PersonaRequest,
    ConfigRequest, ConfigResponse,
    ClearRequest, ClearResponse,
    SessionInfo, HealthResponse
)
from chatbot.core import chatbot
from chatbot.personas import list_personas, get_persona
from config import config

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Check the health status of the chatbot"""
    return HealthResponse(
        status="healthy" if chatbot.model else "degraded",
        model=config.GEMINI_MODEL,
        api_configured=config.validate()
    )


@router.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def send_message(request: ChatRequest):
    """
    Send a message to the chatbot and get a response
    
    - **message**: The user's message to send
    - **session_id**: Optional session identifier (default: "default")
    """
    result = await chatbot.send_message(
        session_id=request.session_id,
        user_input=request.message
    )
    return ChatResponse(**result)


@router.post("/clear", response_model=ClearResponse, tags=["Session"])
async def clear_session(request: ClearRequest):
    """
    Clear the conversation history for a session
    
    - **session_id**: The session to clear (default: "default")
    """
    success = chatbot.clear_session(request.session_id)
    return ClearResponse(
        success=success,
        message="Conversation cleared successfully" if success else "Session not found"
    )


@router.get("/session/{session_id}", response_model=SessionInfo, tags=["Session"])
async def get_session_info(session_id: str):
    """
    Get information about a specific session including history
    
    - **session_id**: The session identifier
    """
    info = chatbot.get_session_info(session_id)
    if not info:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionInfo(**info)


@router.delete("/session/{session_id}", tags=["Session"])
async def delete_session(session_id: str):
    """
    Delete a session entirely
    
    - **session_id**: The session to delete
    """
    success = chatbot.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"success": True, "message": f"Session {session_id} deleted"}


@router.get("/personas", response_model=PersonaListResponse, tags=["Personas"])
async def get_personas():
    """Get list of all available personas"""
    personas = list_personas()
    return PersonaListResponse(
        personas=[PersonaInfo(**p) for p in personas]
    )


@router.post("/persona", tags=["Personas"])
async def set_persona(request: PersonaRequest):
    """
    Set the persona for a session
    
    - **session_id**: The session to update
    - **persona_id**: The ID of the persona to use
    """
    success = chatbot.update_session_config(
        session_id=request.session_id,
        persona_id=request.persona_id
    )
    
    if not success:
        # Create session with persona if doesn't exist
        chatbot.create_session(
            session_id=request.session_id,
            persona_id=request.persona_id
        )
    
    persona = get_persona(request.persona_id)
    return {
        "success": True,
        "session_id": request.session_id,
        "persona": {
            "id": persona.id,
            "name": persona.name,
            "icon": persona.icon
        }
    }


@router.get("/config/{session_id}", response_model=ConfigResponse, tags=["Configuration"])
async def get_config(session_id: str):
    """
    Get the current configuration for a session
    
    - **session_id**: The session identifier
    """
    session = chatbot.get_or_create_session(session_id)
    persona = get_persona(session.persona_id)
    
    return ConfigResponse(
        success=True,
        session_id=session_id,
        temperature=session.temperature,
        max_tokens=session.max_tokens,
        top_p=session.top_p,
        top_k=session.top_k,
        persona_id=session.persona_id,
        persona_name=persona.name
    )


@router.post("/config", response_model=ConfigResponse, tags=["Configuration"])
async def update_config(request: ConfigRequest):
    """
    Update configuration for a session
    
    - **session_id**: The session to update
    - **temperature**: Optional temperature value (0.0-2.0)
    - **max_tokens**: Optional max output tokens
    - **top_p**: Optional top-p value (0.0-1.0)
    - **top_k**: Optional top-k value
    - **persona_id**: Optional persona to switch to
    """
    # Get or create session
    session = chatbot.get_or_create_session(request.session_id)
    
    # Build update dict from non-None values
    updates = {}
    if request.temperature is not None:
        updates["temperature"] = request.temperature
    if request.max_tokens is not None:
        updates["max_tokens"] = request.max_tokens
    if request.top_p is not None:
        updates["top_p"] = request.top_p
    if request.top_k is not None:
        updates["top_k"] = request.top_k
    if request.persona_id is not None:
        updates["persona_id"] = request.persona_id
    
    # Apply updates
    if updates:
        chatbot.update_session_config(request.session_id, **updates)
    
    # Get updated session
    session = chatbot.get_session(request.session_id)
    persona = get_persona(session.persona_id)
    
    return ConfigResponse(
        success=True,
        session_id=request.session_id,
        temperature=session.temperature,
        max_tokens=session.max_tokens,
        top_p=session.top_p,
        top_k=session.top_k,
        persona_id=session.persona_id,
        persona_name=persona.name
    )
