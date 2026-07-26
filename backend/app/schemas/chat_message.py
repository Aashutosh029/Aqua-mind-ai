from pydantic import BaseModel, ConfigDict
from uuid import UUID
import datetime
from app.models.chat_message import SenderType

class ChatMessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    sender: SenderType
    message: str
    message_type: str
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
