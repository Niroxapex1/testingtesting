from django.urls import path
from .views import ConversationView, ChatAPI, TTSAPI

app_name = "conversations"

urlpatterns = [
    path("", ConversationView.as_view(), name="index"),
    path("api/chat/", ChatAPI.as_view(), name="chat_api"),
    path("api/tts/", TTSAPI.as_view(), name="tts_api"),
]
