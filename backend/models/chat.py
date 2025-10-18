"""
Pydantic models for chat API
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ChatMessage(BaseModel):
    """Single chat message"""
    role: str = Field(..., description="Role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    timestamp: Optional[datetime] = None


class ChatRequest(BaseModel):
    """Chat request from frontend"""
    message: str = Field(..., min_length=1, max_length=5000, description="User message")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for history")

    class Config:
        json_schema_extra = {
            "example": {
                "message": "who is kunal shah?",
                "conversation_id": "conv_123"
            }
        }


class ToolCall(BaseModel):
    """Tool call information"""
    tool_name: str
    tool_input: Dict[str, Any]
    tool_output: Optional[str] = None
    execution_time: Optional[float] = None


class ChatResponse(BaseModel):
    """Chat response to frontend"""
    content: str = Field(..., description="Assistant response")
    tools_called: List[ToolCall] = Field(default_factory=list, description="Tools used")
    conversation_id: str

    class Config:
        json_schema_extra = {
            "example": {
                "content": "Kunal Shah is the founder of CRED...",
                "tools_called": [
                    {
                        "tool_name": "search_person",
                        "tool_input": {"name": "kunal shah"},
                        "execution_time": 1.23
                    }
                ],
                "conversation_id": "conv_123"
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., description="'healthy' or 'unhealthy'")
    neo4j_connected: bool
    timestamp: datetime
    version: str = "0.1.0"
