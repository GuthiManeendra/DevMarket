from django.urls import path

from .views import AssistantChatView, AssistantLeadView

urlpatterns = [
    path('chat/', AssistantChatView.as_view(), name='assistant-chat'),
    path('leads/', AssistantLeadView.as_view(), name='assistant-lead'),
]
