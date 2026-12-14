from datetime import timedelta
import re

from django.utils import timezone
from rest_framework import serializers

from .models import AgentLead


class ChatMessageSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=['user', 'assistant'])
    content = serializers.CharField(max_length=2000, trim_whitespace=True)


class AssistantChatSerializer(serializers.Serializer):
    messages = ChatMessageSerializer(many=True, allow_empty=False, max_length=16)

    def validate_messages(self, messages):
        if messages[-1]['role'] != 'user':
            raise serializers.ValidationError('The last message must be from the visitor.')
        if messages[0]['role'] != 'user':
            raise serializers.ValidationError('The first message must be from the visitor.')
        for previous, current in zip(messages, messages[1:]):
            if previous['role'] == current['role']:
                raise serializers.ValidationError('Conversation messages must alternate between visitor and assistant.')
        if sum(len(message['content']) for message in messages) > 12000:
            raise serializers.ValidationError('The conversation is too long. Start a new chat.')
        return messages


class AgentLeadSerializer(serializers.ModelSerializer):
    website = serializers.CharField(required=False, allow_blank=True, write_only=True, max_length=200)
    service_required = serializers.CharField(max_length=180, trim_whitespace=True)

    class Meta:
        model = AgentLead
        fields = [
            'lead_type',
            'name',
            'email',
            'phone',
            'company',
            'service_required',
            'project_description',
            'requirements',
            'budget',
            'timeline',
            'product',
            'privacy_consent',
            'website',
        ]

    def validate_name(self, value):
        return value.strip()

    def validate_email(self, value):
        return value.strip().lower()

    def validate_phone(self, value):
        value = value.strip()
        if value and (
            not re.fullmatch(r'[+()\d.\-\s]+', value)
            or not 7 <= sum(character.isdigit() for character in value) <= 20
        ):
            raise serializers.ValidationError('Enter a valid phone number.')
        return value

    def validate_company(self, value):
        return value.strip()

    def validate_service_required(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Tell us which service or product you need.')
        return value

    def validate_project_description(self, value):
        return value.strip()

    def validate_requirements(self, value):
        value = value.strip()
        if len(value) < 10:
            raise serializers.ValidationError('Please share at least 10 characters about your request.')
        return value

    def validate_budget(self, value):
        return value.strip()

    def validate_timeline(self, value):
        return value.strip()

    def validate_product(self, value):
        return value.strip()

    def validate(self, attrs):
        if (
            attrs['lead_type'] == AgentLead.LeadType.PROJECT
            and len(attrs.get('project_description', '').strip()) < 10
        ):
            raise serializers.ValidationError({
                'project_description': (
                    'Please describe the project in at least 10 characters.'
                ),
            })
        duplicate_exists = AgentLead.objects.filter(
            lead_type=attrs['lead_type'],
            email__iexact=attrs['email'],
            requirements=attrs['requirements'],
            created_at__gte=timezone.now() - timedelta(minutes=10),
        ).exists()
        if duplicate_exists:
            raise serializers.ValidationError(
                'This inquiry was already submitted recently.'
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop('website', None)
        return super().create(validated_data)

    def validate_privacy_consent(self, value):
        if not value:
            raise serializers.ValidationError('Consent is required to submit an inquiry.')
        return value

    def validate_website(self, value):
        if value:
            raise serializers.ValidationError('Unable to submit inquiry.')
        return value
