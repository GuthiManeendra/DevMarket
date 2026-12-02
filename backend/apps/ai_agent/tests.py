from unittest.mock import patch

from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from .models import AgentLead
from .services import AssistantUnavailable, generate_reply


class AssistantApiTests(APITestCase):
    def test_chat_returns_provider_reply(self):
        with patch('apps.ai_agent.views.generate_reply', return_value='Here are some projects.') as generate:
            response = self.client.post(
                '/api/assistant/chat/',
                {'messages': [{'role': 'user', 'content': 'Show me projects'}]},
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {'reply': 'Here are some projects.'})
        generate.assert_called_once()

    def test_chat_requires_last_message_from_visitor(self):
        response = self.client.post(
            '/api/assistant/chat/',
            {'messages': [{'role': 'assistant', 'content': 'Hello'}]},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_chat_returns_service_unavailable_when_provider_is_not_configured(self):
        with patch(
            'apps.ai_agent.views.generate_reply',
            side_effect=AssistantUnavailable('The AI assistant is not configured.'),
        ):
            response = self.client.post(
                '/api/assistant/chat/',
                {'messages': [{'role': 'user', 'content': 'Hello'}]},
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertIn('detail', response.data)

    def test_lead_requires_explicit_consent(self):
        response = self.client.post(
            '/api/assistant/leads/',
            {
                'lead_type': 'project',
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'requirements': 'I need a responsive booking website.',
                'privacy_consent': False,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AgentLead.objects.count(), 0)

    def test_lead_submission_is_saved_for_admin_follow_up(self):
        response = self.client.post(
            '/api/assistant/leads/',
            {
                'lead_type': 'project',
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'phone': '+91 9876543210',
                'requirements': 'I need a responsive booking website.',
                'budget': '₹20,000',
                'product': '',
                'privacy_consent': True,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        lead = AgentLead.objects.get()
        self.assertEqual(lead.email, 'taylor@example.com')
        self.assertEqual(lead.budget, '₹20,000')
        self.assertEqual(lead.status, 'new')

    def test_lead_honeypot_rejects_bot_submission(self):
        response = self.client.post(
            '/api/assistant/leads/',
            {
                'lead_type': 'purchase',
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'requirements': 'I have a question about a listed product.',
                'privacy_consent': True,
                'website': 'https://spam.example',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AgentLead.objects.count(), 0)


class AssistantServiceTests(APITestCase):
    @override_settings(
        AI_AGENT_API_KEY='test-key',
        AI_AGENT_API_URL='https://ai.example.test/v1/chat/completions',
        AI_AGENT_MODEL='test-model',
    )
    @patch('apps.ai_agent.services.requests.post')
    def test_provider_request_uses_server_secret_and_system_prompt(self, post):
        provider_response = post.return_value
        provider_response.json.return_value = {
            'choices': [{'message': {'content': 'Welcome to Repohaus.'}}],
        }

        reply = generate_reply([{'role': 'user', 'content': 'Hello'}])

        self.assertEqual(reply, 'Welcome to Repohaus.')
        request = post.call_args
        self.assertEqual(request.args[0], 'https://ai.example.test/v1/chat/completions')
        self.assertEqual(request.kwargs['headers']['Authorization'], 'Bearer test-key')
        self.assertIn('Repohaus website assistant', request.kwargs['json']['messages'][0]['content'])
        self.assertEqual(request.kwargs['json']['model'], 'test-model')

