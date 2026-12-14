import logging

from django.utils.decorators import method_decorator
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .models import AgentLead
from .serializers import AgentLeadSerializer, AssistantChatSerializer
from .services import (
    AssistantUnavailable,
    check_ollama_health,
    generate_reply,
)

logger = logging.getLogger(__name__)


@method_decorator(csrf_protect, name='dispatch')
class AssistantChatView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'ai_chat'
    serializer_class = AssistantChatSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            reply = generate_reply(serializer.validated_data['messages'])
        except AssistantUnavailable as error:
            return Response(
                {'detail': str(error)},
                status=error.status_code,
            )
        return Response({'reply': reply}, status=status.HTTP_200_OK)


@method_decorator(csrf_protect, name='dispatch')
class AssistantLeadView(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'ai_lead'
    serializer_class = AgentLeadSerializer
    queryset = AgentLead.objects.all()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead = serializer.save()
        logger.info(
            'AI assistant inquiry submitted: id=%s type=%s',
            lead.pk,
            lead.lead_type,
        )
        return Response(
            {'message': 'Your inquiry has been sent to the Repohaus team.'},
            status=status.HTTP_201_CREATED,
        )


@method_decorator(ensure_csrf_cookie, name='dispatch')
class AssistantHealthView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = []

    def get(self, request, *args, **kwargs):
        health = check_ollama_health()
        health['csrf_token'] = get_token(request)
        response_status = (
            status.HTTP_200_OK
            if health['status'] == 'ready'
            else status.HTTP_503_SERVICE_UNAVAILABLE
        )
        return Response(health, status=response_status)
