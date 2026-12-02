import logging

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .models import AgentLead
from .serializers import AgentLeadSerializer, AssistantChatSerializer
from .services import AssistantUnavailable, generate_reply

logger = logging.getLogger(__name__)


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
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({'reply': reply}, status=status.HTTP_200_OK)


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
