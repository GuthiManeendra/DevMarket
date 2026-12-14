from decimal import Decimal
from unittest.mock import patch

import requests
from django.core.cache import cache
from django.test import Client, override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.portfolios.models import PortfolioCategory, PortfolioTemplate
from apps.products.models import Project, ProjectCategory

from .models import AgentLead
from .services import AssistantUnavailable, build_company_context, generate_reply


class AssistantApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        address = sum(map(ord, self._testMethodName)) % 65534 + 1
        self.client.defaults['REMOTE_ADDR'] = f'192.0.{address // 256}.{address % 256}'

    def test_chat_returns_ollama_reply(self):
        with patch(
            'apps.ai_agent.views.generate_reply',
            return_value='Here are some published projects.',
        ) as generate:
            response = self.client.post(
                '/api/ai-chat/',
                {'messages': [{'role': 'user', 'content': 'Show me projects'}]},
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {'reply': 'Here are some published projects.'})
        generate.assert_called_once()

    def test_chat_rejects_non_alternating_messages(self):
        response = self.client.post(
            '/api/ai-chat/',
            {
                'messages': [
                    {'role': 'user', 'content': 'Hello'},
                    {'role': 'user', 'content': 'Show projects'},
                ],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_chat_returns_service_unavailable_when_ollama_is_offline(self):
        with patch(
            'apps.ai_agent.views.generate_reply',
            side_effect=AssistantUnavailable('The local AI assistant is offline.'),
        ):
            response = self.client.post(
                '/api/ai-chat/',
                {'messages': [{'role': 'user', 'content': 'Hello'}]},
                format='json',
            )

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.data['detail'], 'The local AI assistant is offline.')

    @patch('apps.ai_agent.views.check_ollama_health')
    def test_health_reports_ready_model(self, check_health):
        check_health.return_value = {
            'status': 'ready',
            'model_available': True,
            'message': 'The local AI assistant is ready.',
        }

        response = self.client.get('/api/ai-health/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['model_available'])

    @patch('apps.ai_agent.views.check_ollama_health')
    def test_health_reports_unavailable_model(self, check_health):
        check_health.return_value = {
            'status': 'model_unavailable',
            'model_available': False,
            'message': 'The configured local AI model is not installed.',
        }

        response = self.client.get('/api/ai-health/')

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertFalse(response.data['model_available'])

    def test_lead_requires_explicit_consent(self):
        response = self.client.post(
            '/api/project-inquiry/',
            {
                'lead_type': 'project',
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'service_required': 'Custom project',
                'project_description': 'A responsive booking system.',
                'requirements': 'I need a responsive booking website.',
                'privacy_consent': False,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AgentLead.objects.count(), 0)

    def test_project_lead_requires_a_description(self):
        response = self.client.post(
            '/api/project-inquiry/',
            {
                'lead_type': 'project',
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'service_required': 'Custom project',
                'requirements': 'I need a responsive booking website.',
                'privacy_consent': True,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('project_description', response.data)
        self.assertEqual(AgentLead.objects.count(), 0)

    def test_lead_submission_saves_all_project_details(self):
        response = self.client.post(
            '/api/project-inquiry/',
            {
                'lead_type': 'project',
                'name': 'Taylor',
                'email': 'Taylor@example.com',
                'phone': '+91 9876543210',
                'company': 'Example Studio',
                'service_required': 'Portfolio website',
                'project_description': 'A portfolio for our design team.',
                'requirements': 'We need a responsive website with project galleries.',
                'budget': '₹20,000',
                'timeline': 'Start next month',
                'privacy_consent': True,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        lead = AgentLead.objects.get()
        self.assertEqual(lead.email, 'taylor@example.com')
        self.assertEqual(lead.company, 'Example Studio')
        self.assertEqual(lead.service_required, 'Portfolio website')
        self.assertEqual(lead.budget, '₹20,000')
        self.assertEqual(lead.timeline, 'Start next month')
        self.assertEqual(lead.status, 'new')

    def test_invalid_phone_is_rejected(self):
        response = self.client.post(
            '/api/project-inquiry/',
            {
                'lead_type': 'project',
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'phone': 'abc',
                'service_required': 'Custom project',
                'project_description': 'A responsive booking system.',
                'requirements': 'I need a responsive booking website.',
                'privacy_consent': True,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AgentLead.objects.count(), 0)

    def test_duplicate_inquiry_is_rejected(self):
        payload = {
            'lead_type': 'project',
            'name': 'Taylor',
            'email': 'taylor@example.com',
            'service_required': 'Custom project',
            'project_description': 'A responsive booking system.',
            'requirements': 'I need a responsive booking website.',
            'privacy_consent': True,
        }
        first_response = self.client.post(
            '/api/project-inquiry/',
            payload,
            format='json',
        )
        duplicate_response = self.client.post(
            '/api/project-inquiry/',
            payload,
            format='json',
        )

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(duplicate_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AgentLead.objects.count(), 1)

    def test_lead_honeypot_rejects_bot_submission(self):
        response = self.client.post(
            '/api/project-inquiry/',
            {
                'lead_type': 'purchase',
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'service_required': 'Listed project',
                'requirements': 'I have a question about a listed product.',
                'privacy_consent': True,
                'website': 'https://spam.example',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(AgentLead.objects.count(), 0)

    @patch('apps.ai_agent.views.check_ollama_health')
    def test_inquiry_requires_csrf_token(self, check_health):
        check_health.return_value = {
            'status': 'ready',
            'model_available': True,
            'message': 'The local AI assistant is ready.',
        }
        client = Client(enforce_csrf_checks=True)
        response = client.post(
            '/api/project-inquiry/',
            {
                'lead_type': 'project',
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'service_required': 'Custom project',
                'project_description': 'A responsive booking system.',
                'requirements': 'I need a responsive booking website.',
                'privacy_consent': True,
            },
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 403)

        health = client.get('/api/ai-health/')
        self.assertIn('csrftoken', health.cookies)
        csrf_token = health.cookies['csrftoken'].value
        response = client.post(
            '/api/project-inquiry/',
            {
                'lead_type': 'project',
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'service_required': 'Custom project',
                'project_description': 'A responsive booking system.',
                'requirements': 'I need a responsive booking website.',
                'privacy_consent': True,
            },
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(response.status_code, 201)


@override_settings(
    OLLAMA_BASE_URL='http://ollama.test:11434',
    OLLAMA_MODEL='llama3.1',
)
class OllamaServiceTests(APITestCase):
    def setUp(self):
        project_category = ProjectCategory.objects.create(
            name='Web Development',
            slug='web-development',
        )
        Project.objects.create(
            title='Published catalog project',
            slug='published-catalog-project',
            short_description='A React scheduling system.',
            description='A project description with useful details.',
            category=project_category,
            project_type=Project.ProjectType.PROFESSIONAL,
            difficulty_level=Project.DifficultyLevel.BEGINNER,
            technologies=['React'],
            key_features=['Appointment scheduling'],
            price=Decimal('1200.00'),
            publication_status=Project.PublicationStatus.PUBLISHED,
            is_active=True,
        )
        PortfolioCategory.objects.create(
            name='Standard Professional',
            slug='standard-professional',
            portfolio_type=PortfolioCategory.PortfolioType.STANDARD,
        )
        PortfolioTemplate.objects.create(
            title='Published catalog portfolio',
            slug='published-catalog-portfolio',
            short_description='A responsive developer portfolio.',
            full_description='A portfolio description with useful details.',
            category=PortfolioCategory.objects.get(slug='standard-professional'),
            portfolio_type=PortfolioTemplate.PortfolioType.STANDARD,
            template_code='STD-CATALOG-TEST',
            difficulty_level=PortfolioTemplate.DifficultyLevel.BEGINNER,
            frontend_technology='React',
            base_price=Decimal('900.00'),
            publication_status=PortfolioTemplate.PublicationStatus.PUBLISHED,
            is_active=True,
        )
        Project.objects.create(
            title='Draft project never shown',
            slug='draft-project-never-shown',
            short_description='Draft project that is not for customers.',
            description='Not published.',
            category=project_category,
            project_type=Project.ProjectType.PROFESSIONAL,
            difficulty_level=Project.DifficultyLevel.BEGINNER,
            price=Decimal('1.00'),
            publication_status=Project.PublicationStatus.DRAFT,
            is_active=True,
        )

    def test_company_context_does_not_invent_a_company_description(self):
        context = build_company_context()

        self.assertEqual(
            context['company']['description'],
            'No canonical company description is configured in the company data.',
        )

    @patch('apps.ai_agent.services.requests.post')
    def test_chat_uses_ollama_with_live_relevant_catalog_context(self, post):
        provider_response = post.return_value
        provider_response.status_code = 200
        provider_response.json.return_value = {
            'message': {'content': 'The catalog includes a React scheduling system.'},
        }

        reply = generate_reply([
            {'role': 'user', 'content': 'Show catalog projects and portfolios.'},
        ])

        self.assertEqual(reply, 'The catalog includes a React scheduling system.')
        request = post.call_args
        self.assertEqual(request.args[0], 'http://ollama.test:11434/api/chat')
        self.assertEqual(request.kwargs['json']['model'], 'llama3.1')
        self.assertFalse(request.kwargs['json']['stream'])
        self.assertEqual(request.kwargs['json']['options']['num_ctx'], 4096)
        self.assertEqual(request.kwargs['json']['options']['num_predict'], 128)
        self.assertEqual(request.kwargs['timeout'], (3, 180))
        system_message = request.kwargs['json']['messages'][0]['content']
        self.assertIn('Published catalog project', system_message)
        self.assertIn('Published catalog portfolio', system_message)
        self.assertNotIn('Draft project never shown', system_message)

    @patch('apps.ai_agent.services.requests.post')
    def test_missing_model_response_is_safe(self, post):
        provider_response = post.return_value
        provider_response.status_code = 404

        with self.assertRaisesRegex(AssistantUnavailable, 'model is unavailable'):
            generate_reply([{'role': 'user', 'content': 'Hello'}])

    @patch('apps.ai_agent.services.requests.post', side_effect=requests.ConnectionError)
    def test_offline_ollama_has_safe_error(self, post):
        with self.assertRaisesRegex(AssistantUnavailable, 'offline'):
            generate_reply([{'role': 'user', 'content': 'Hello'}])

    @patch('apps.ai_agent.services.requests.post', side_effect=requests.Timeout)
    def test_ollama_timeout_has_safe_error(self, post):
        with self.assertRaisesRegex(AssistantUnavailable, 'too long'):
            generate_reply([{'role': 'user', 'content': 'Hello'}])

    @patch('apps.ai_agent.services.requests.get')
    def test_health_checks_configured_model(self, get):
        get.return_value.status_code = 200
        get.return_value.json.return_value = {
            'models': [{'name': 'llama3.1:latest'}],
        }

        from .services import check_ollama_health

        health = check_ollama_health()

        self.assertEqual(get.call_args.args[0], 'http://ollama.test:11434/api/tags')
        self.assertEqual(health['status'], 'ready')
        self.assertTrue(health['model_available'])

    @patch('apps.ai_agent.services.requests.get', side_effect=requests.ConnectionError)
    def test_health_handles_offline_ollama(self, get):
        from .services import check_ollama_health

        health = check_ollama_health()

        self.assertEqual(health['status'], 'offline')
        self.assertFalse(health['model_available'])
