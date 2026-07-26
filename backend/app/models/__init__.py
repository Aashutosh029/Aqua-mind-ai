# Export all models so they can be easily imported from app.models
from .district import District
from .crop import Crop
from .weather import Weather
from .groundwater import Groundwater
from .user import User
from .conversation import Conversation
from .chat_message import ChatMessage
from .ai_report import AIReport
from .user_preferences import UserPreferences

__all__ = [
    "District",
    "Crop",
    "Weather",
    "Groundwater",
    "User",
    "Conversation",
    "ChatMessage",
    "AIReport",
    "UserPreferences"
]
