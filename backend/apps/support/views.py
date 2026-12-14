import json
import logging
import secrets

from django.contrib.auth.hashers import check_password, make_password
from django.conf import settings
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt, csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from rest_framework import generics, permissions, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import (
    CallTranscript,
    SupportConversation,
    SupportMessage,
    SupportRequest,
    VoiceCall,
)
from .serializers import (
    ConversationCreateSerializer,
    SupportChatSerializer,
    SupportHandoffSerializer,
    VoiceCallEndSerializer,
    VoiceSessionSerializer,
)
from .services import (
    SupportServiceUnavailable,
    create_live_session,
    generate_support_reply,
    process_whatsapp_webhook,
    verify_whatsapp_signature,
    verify_whatsapp_subscription,
)

logger = logging.getLogger(__name__)


def _browser_conversation(request, data):
    conversation_id = data.get('conversation_id')
    access_token = data.get('access_token', '')
    raw_token = ''

    if conversation_id:
        conversation = SupportConversation.objects.filter(
            pk=conversation_id,
            channel=SupportConversation.Channel.WEB,
        ).first()
        if not conversation:
            raise NotFound('Support conversation not found.')
        if request.user.is_authenticated and conversation.user_id == request.user.pk:
            return conversation, raw_token
        if not conversation.user_id and access_token and check_password(
            access_token,
            conversation.access_token_hash,
        ):
            if request.user.is_authenticated:
                conversation.user = request.user
                conversation.save(update_fields=['user', 'updated_at'])
            return conversation, raw_token
        raise PermissionDenied('You cannot access this support conversation.')

    conversation = SupportConversation(
        channel=SupportConversation.Channel.WEB,
        user=request.user if request.user.is_authenticated else None,
    )
    if not request.user.is_authenticated:
        raw_token = secrets.token_urlsafe(32)
        conversation.access_token_hash = make_password(raw_token)
    conversation.save()
    return conversation, raw_token


def _conversation_response(conversation, access_token=''):
    return {
        'conversation_id': str(conversation.pk),
        'access_token': access_token or None,
    }


@method_decorator(csrf_protect, name='dispatch')
class SupportConversationCreateView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'support_session'
    serializer_class = ConversationCreateSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conversation, access_token = _browser_conversation(
            request,
            serializer.validated_data,
        )
        return Response(
            _conversation_response(conversation, access_token),
            status=(
                status.HTTP_201_CREATED
                if not serializer.validated_data.get('conversation_id')
                else status.HTTP_200_OK
            ),
        )


@method_decorator(csrf_protect, name='dispatch')
class SupportChatView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'support_chat'
    serializer_class = SupportChatSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        conversation, access_token = _browser_conversation(request, data)
        SupportMessage.objects.create(
            conversation=conversation,
            role=SupportMessage.Role.CUSTOMER,
            content=data['message'],
        )
        history = list(
            conversation.messages.filter(
                role__in=[
                    SupportMessage.Role.CUSTOMER,
                    SupportMessage.Role.ASSISTANT,
                ]
            ).order_by('-created_at', '-pk')[:12]
        )
        history.reverse()
        messages = [
            {
                'role': 'user' if entry.role == SupportMessage.Role.CUSTOMER else 'assistant',
                'content': entry.content,
            }
            for entry in history
        ]
        try:
            reply = generate_support_reply(messages)
        except SupportServiceUnavailable as error:
            return Response(
                {'detail': str(error), **_conversation_response(conversation, access_token)},
                status=error.status_code,
            )
        SupportMessage.objects.create(
            conversation=conversation,
            role=SupportMessage.Role.ASSISTANT,
            content=reply,
            delivery_status=SupportMessage.DeliveryStatus.SENT,
        )
        conversation.save(update_fields=['updated_at'])
        return Response({
            'reply': reply,
            **_conversation_response(conversation, access_token),
        })


class SupportConversationListView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        conversations = SupportConversation.objects.filter(
            user=request.user,
            channel=SupportConversation.Channel.WEB,
        )[:50]
        results = []
        for conversation in conversations:
            results.append({
                'conversation_id': str(conversation.pk),
                'status': conversation.status,
                'updated_at': conversation.updated_at,
                'messages': list(
                    conversation.messages
                    .filter(role__in=[
                        SupportMessage.Role.CUSTOMER,
                        SupportMessage.Role.ASSISTANT,
                        SupportMessage.Role.HUMAN,
                    ])
                    .values('role', 'content', 'created_at')[:50]
                ),
            })
        return Response({'results': results})


@method_decorator(csrf_protect, name='dispatch')
class SupportHandoffView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'support_handoff'
    serializer_class = SupportHandoffSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        conversation, access_token = _browser_conversation(request, data)
        support_request = SupportRequest.objects.create(
            conversation=conversation,
            customer_name=data['name'].strip()[:150],
            customer_email=data['email'].strip().lower(),
            customer_phone=data.get('phone', '').strip(),
            subject=data['subject'].strip(),
            details=data['details'],
            consented_at=timezone.now(),
        )
        conversation.status = SupportConversation.Status.WAITING_HUMAN
        conversation.save(update_fields=['status', 'updated_at'])
        logger.info(
            'Human support request created: id=%s conversation=%s',
            support_request.pk,
            conversation.pk,
        )
        return Response(
            {
                'message': (
                    'Your request is in the Repohaus support queue. A representative '
                    'can review it in the support dashboard and follow up using your details.'
                ),
                **_conversation_response(conversation, access_token),
            },
            status=status.HTTP_201_CREATED,
        )


@method_decorator(csrf_protect, name='dispatch')
class VoiceSessionView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'support_voice'
    serializer_class = VoiceSessionSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        conversation, access_token = _browser_conversation(request, data)
        voice_call = VoiceCall.objects.create(
            conversation=conversation,
            transcript_consent=data['transcript_consent'],
        )
        recent_messages = list(
            conversation.messages
            .filter(role__in=[
                SupportMessage.Role.CUSTOMER,
                SupportMessage.Role.ASSISTANT,
            ])
            .order_by('-created_at', '-pk')[:8]
        )
        recent_messages.reverse()
        history = [
            {
                'role': (
                    'user'
                    if message.role == SupportMessage.Role.CUSTOMER
                    else 'assistant'
                ),
                'content': message.content[:1000],
            }
            for message in recent_messages
        ]
        latest_customer_message = next(
            (
                message['content']
                for message in reversed(history)
                if message['role'] == 'user'
            ),
            '',
        )
        try:
            live_session = create_live_session(
                data['sdp'],
                query=latest_customer_message,
                conversation_history=history,
            )
        except SupportServiceUnavailable as error:
            voice_call.status = VoiceCall.Status.FAILED
            voice_call.ended_at = timezone.now()
            voice_call.save(update_fields=['status', 'ended_at'])
            return Response(
                {'detail': str(error), **_conversation_response(conversation, access_token)},
                status=error.status_code,
            )
        voice_call.status = VoiceCall.Status.ACTIVE
        voice_call.provider_session_id = live_session['session_id'][:160]
        voice_call.save(update_fields=['status', 'provider_session_id'])
        return Response({
            'sdp': live_session['sdp'],
            'call_id': str(voice_call.pk),
            **_conversation_response(conversation, access_token),
        }, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name='dispatch')
class VoiceCallEndView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'support_voice'
    serializer_class = VoiceCallEndSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        conversation, _ = _browser_conversation(request, data)
        voice_call = VoiceCall.objects.filter(
            pk=data['call_id'],
            conversation=conversation,
        ).first()
        if not voice_call:
            raise NotFound('Voice call not found.')
        with transaction.atomic():
            if voice_call.ended_at is None:
                voice_call.status = (
                    VoiceCall.Status.COMPLETED
                    if data['status'] == 'completed'
                    else VoiceCall.Status.FAILED
                )
                voice_call.ended_at = timezone.now()
                voice_call.save(update_fields=['status', 'ended_at'])
                if voice_call.transcript_consent:
                    CallTranscript.objects.bulk_create([
                        CallTranscript(
                            voice_call=voice_call,
                            speaker=entry['speaker'],
                            content=entry['content'],
                        )
                        for entry in data.get('transcript', [])
                    ])
        return Response({'status': voice_call.status})


@method_decorator(ensure_csrf_cookie, name='dispatch')
class SupportHealthView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = []

    def get(self, request, *args, **kwargs):
        whatsapp_ready = all([
            settings.WHATSAPP_ACCESS_TOKEN,
            settings.WHATSAPP_PHONE_NUMBER_ID,
            settings.WHATSAPP_APP_SECRET,
            settings.WHATSAPP_WEBHOOK_VERIFY_TOKEN,
        ])
        return Response({
            'status': 'ready' if settings.OPENAI_API_KEY else 'degraded',
            'channels': {
                'website_chat': bool(settings.OPENAI_API_KEY),
                'voice': bool(settings.OPENAI_API_KEY),
                'whatsapp_webhook': bool(whatsapp_ready),
                'whatsapp_link': bool(settings.WHATSAPP_PUBLIC_NUMBER),
                'google_sheets_knowledge': bool(
                    settings.GOOGLE_SHEETS_API_URL
                    and settings.GOOGLE_SHEETS_API_SHARED_SECRET
                ),
                'human_handoff': True,
            },
            'message': (
                'Support channels are ready.'
                if settings.OPENAI_API_KEY
                else 'AI support needs server configuration; human support requests remain available.'
            ),
            'whatsapp_url': (
                'https://wa.me/'
                + ''.join(
                    character
                    for character in settings.WHATSAPP_PUBLIC_NUMBER
                    if character.isdigit()
                )
                if any(character.isdigit() for character in settings.WHATSAPP_PUBLIC_NUMBER)
                else ''
            ),
            'csrf_token': get_token(request),
        })


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def whatsapp_webhook(request):
    if request.method == 'GET':
        mode = request.GET.get('hub.mode', '')
        token = request.GET.get('hub.verify_token', '')
        challenge = request.GET.get('hub.challenge', '')
        if verify_whatsapp_subscription(mode, token, challenge):
            return HttpResponse(challenge, content_type='text/plain')
        return HttpResponse(status=403)

    content_length = request.META.get('CONTENT_LENGTH')
    if content_length and content_length.isdigit() and int(content_length) > 1024 * 1024:
        return JsonResponse({'detail': 'Webhook payload is too large.'}, status=413)
    raw_body = request.body
    if len(raw_body) > 1024 * 1024:
        return JsonResponse({'detail': 'Webhook payload is too large.'}, status=413)
    if not verify_whatsapp_signature(
        raw_body,
        request.headers.get('X-Hub-Signature-256', ''),
    ):
        return HttpResponse(status=403)
    try:
        payload = json.loads(raw_body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({'detail': 'Invalid webhook payload.'}, status=400)
    if not isinstance(payload, dict):
        return JsonResponse({'detail': 'Invalid webhook payload.'}, status=400)
    try:
        process_whatsapp_webhook(payload)
    except SupportServiceUnavailable as error:
        return JsonResponse({'detail': str(error)}, status=error.status_code)
    except Exception as error:
        logger.error(
            'WhatsApp webhook processing failed: %s',
            error.__class__.__name__,
        )
        return JsonResponse(
            {'detail': 'Webhook processing failed.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    return JsonResponse({'received': True})
