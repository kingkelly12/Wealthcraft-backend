"""
Pydantic schemas for chat operations
"""
from pydantic import BaseModel, Field, UUID4
from typing import Optional


class SendMessageRequest(BaseModel):
    """Request schema for sending a chat message"""
    recipient_id: UUID4 = Field(description="ID of the message recipient")
    content: str = Field(min_length=1, max_length=1000, description="Message content")
    reply_to_id: Optional[UUID4] = Field(default=None, description="The earlier message in this chat being replied to")
    
    class Config:
        json_schema_extra = {
            "example": {
                "recipient_id": "123e4567-e89b-12d3-a456-426614174000",
                "content": "Hey! How's your investment portfolio doing?"
            }
        }


class ReactRequest(BaseModel):
    """React to a message in a player chat. emoji None (or the same emoji again) removes yours."""
    message_id: UUID4
    emoji: Optional[str] = Field(default=None, max_length=16)


class SendMessageResponse(BaseModel):
    """Response schema for sending a message"""
    success: bool
    message: str
    message_id: Optional[UUID4] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Message sent successfully",
                "message_id": "987e6543-e21b-12d3-a456-426614174000"
            }
        }
