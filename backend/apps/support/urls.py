from django.urls import path

from .views import (
    SupportChatView,
    SupportConversationCreateView,
    SupportConversationListView,
    SupportHandoffView,
    SupportHealthView,
    VoiceCallEndView,
    VoiceSessionView,
)

urlpatterns = [
    path('health/', SupportHealthView.as_view(), name='support-health'),
    path('conversations/', SupportConversationCreateView.as_view(), name='support-conversation-create'),
    path('conversations/mine/', SupportConversationListView.as_view(), name='support-conversation-list'),
    path('chat/', SupportChatView.as_view(), name='support-chat'),
    path('human-handoff/', SupportHandoffView.as_view(), name='support-human-handoff'),
    path('voice/session/', VoiceSessionView.as_view(), name='support-voice-session'),
    path('voice/session/end/', VoiceCallEndView.as_view(), name='support-voice-end'),
]
