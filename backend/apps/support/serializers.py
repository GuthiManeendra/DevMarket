import re

from rest_framework import serializers

from .models import SupportMessage


class ConversationCreateSerializer(serializers.Serializer):
    conversation_id = serializers.UUIDField(required=False)
    access_token = serializers.CharField(required=False, allow_blank=False, max_length=128)


class SupportChatSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=2000, trim_whitespace=True)
    conversation_id = serializers.UUIDField(required=False)
    access_token = serializers.CharField(required=False, allow_blank=False, max_length=128)


class SupportHandoffSerializer(serializers.Serializer):
    conversation_id = serializers.UUIDField(required=False)
    access_token = serializers.CharField(required=False, allow_blank=False, max_length=128)
    name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=40, required=False, allow_blank=True)
    subject = serializers.CharField(max_length=180)
    details = serializers.CharField(max_length=3000, trim_whitespace=True)
    consent = serializers.BooleanField()

    def validate_details(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError('Please include at least 10 characters.')
        return value.strip()

    def validate_phone(self, value):
        phone = value.strip()
        if not phone:
            return phone
        if not re.fullmatch(r'\+?[0-9][0-9\s().-]*', phone):
            raise serializers.ValidationError('Enter a valid phone number.')
        digits = re.sub(r'\D', '', phone)
        if not 7 <= len(digits) <= 15:
            raise serializers.ValidationError('Enter a valid phone number.')
        return phone

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError(
                'Consent is required before support details can be sent.'
            )
        return value

    def validate(self, attrs):
        request = self.context['request']
        user = request.user
        if user.is_authenticated:
            if not attrs.get('name'):
                attrs['name'] = user.get_full_name() or user.username
            if not attrs.get('email'):
                attrs['email'] = user.email
        if not attrs.get('name', '').strip() or not attrs.get('email', '').strip():
            raise serializers.ValidationError({
                'email': 'Your name and email are required so a representative can reply.',
            })
        return attrs


class VoiceSessionSerializer(serializers.Serializer):
    sdp = serializers.CharField(max_length=128000, trim_whitespace=True)
    conversation_id = serializers.UUIDField(required=False)
    access_token = serializers.CharField(required=False, allow_blank=False, max_length=128)
    transcript_consent = serializers.BooleanField(required=False, default=False)

    def validate_sdp(self, value):
        if not value.strip().startswith('v=0'):
            raise serializers.ValidationError('A valid WebRTC offer is required.')
        return value


class VoiceCallEndSerializer(serializers.Serializer):
    conversation_id = serializers.UUIDField()
    access_token = serializers.CharField(required=False, allow_blank=False, max_length=128)
    call_id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=['completed', 'failed'])
    transcript = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        max_length=40,
    )

    def validate_transcript(self, entries):
        validated = []
        total_length = 0
        for entry in entries:
            speaker = entry.get('speaker')
            content = entry.get('content')
            if (
                speaker not in {
                    SupportMessage.Role.CUSTOMER,
                    SupportMessage.Role.ASSISTANT,
                }
                or not isinstance(content, str)
                or not content.strip()
            ):
                raise serializers.ValidationError(
                    'Each transcript entry needs a valid speaker and message.'
                )
            text = content.strip()[:1000]
            total_length += len(text)
            if total_length > 12000:
                raise serializers.ValidationError('The voice transcript is too long.')
            validated.append({'speaker': speaker, 'content': text})
        return validated
