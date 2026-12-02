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
        if sum(len(message['content']) for message in messages) > 12000:
            raise serializers.ValidationError('The conversation is too long. Start a new chat.')
        return messages


class AgentLeadSerializer(serializers.ModelSerializer):
    website = serializers.CharField(required=False, allow_blank=True, write_only=True, max_length=200)

    class Meta:
        model = AgentLead
        fields = [
            'lead_type',
            'name',
            'email',
            'phone',
            'requirements',
            'budget',
            'product',
            'privacy_consent',
            'website',
        ]

    def validate_name(self, value):
        return value.strip()

    def validate_requirements(self, value):
        value = value.strip()
        if len(value) < 10:
            raise serializers.ValidationError('Please share at least 10 characters about your request.')
        return value

    def validate_privacy_consent(self, value):
        if not value:
            raise serializers.ValidationError('Consent is required to submit an inquiry.')
        return value

    def validate_website(self, value):
        if value:
            raise serializers.ValidationError('Unable to submit inquiry.')
        return value
