from django.urls import path

from .views import AssistantChatView, AssistantHealthView, AssistantLeadView

urlpatterns = [
    path('ai-chat/', AssistantChatView.as_view(), name='ai-chat'),
    path('project-inquiry/', AssistantLeadView.as_view(), name='project-inquiry'),
    path('ai-health/', AssistantHealthView.as_view(), name='ai-health'),
]
