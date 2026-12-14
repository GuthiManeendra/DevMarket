import hashlib
import hmac
import json
from unittest.mock import patch

from django.core.cache import cache
from django.test import Client, override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    CallTranscript,
    KnowledgeDocument,
    SupportConversation,
    SupportMessage,
    SupportRequest,
    VoiceCall,
)
from .services import (
    SupportServiceUnavailable,
    build_support_context,
    create_live_session,
    generate_support_reply,
    verify_whatsapp_signature,
    verify_whatsapp_subscription,
)
from .google_sheets import retrieve_google_sheets_context


@override_settings(PASSWORD_HASHERS=[
    'django.contrib.auth.hashers.MD5PasswordHasher',
])
class SupportApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.client.defaults['REMOTE_ADDR'] = '192.0.2.41'

    @patch('apps.support.views.generate_support_reply', return_value='Published pricing is listed on each item.')
    def test_chat_creates_private_conversation_and_saves_messages(self, generate):
        response = self.client.post(
            '/api/support/chat/',
            {'message': 'Where can I find the price?'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['reply'], 'Published pricing is listed on each item.')
        self.assertTrue(response.data['conversation_id'])
        self.assertTrue(response.data['access_token'])
        conversation = SupportConversation.objects.get()
        self.assertEqual(conversation.channel, SupportConversation.Channel.WEB)
        self.assertEqual(conversation.messages.count(), 2)
        generate.assert_called_once()

    @patch('apps.support.views.generate_support_reply', return_value='Answer')
    def test_chat_rejects_another_visitors_session_token(self, _generate):
        created = self.client.post(
            '/api/support/conversations/',
            {},
            format='json',
        )
        response = self.client.post(
            '/api/support/chat/',
            {
                'message': 'Hello there',
                'conversation_id': created.data['conversation_id'],
                'access_token': 'not-the-session-token',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(SupportMessage.objects.count(), 0)

    def test_chat_explains_when_openai_is_not_configured(self):
        response = self.client.post(
            '/api/support/chat/',
            {'message': 'Where can I find the price?'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertIn('human representative', response.data['detail'])
        self.assertTrue(response.data['conversation_id'])
        self.assertEqual(SupportMessage.objects.count(), 1)

    def test_conversations_are_only_listed_for_authenticated_owner(self):
        user = self._create_user('owner@example.com')
        owned = SupportConversation.objects.create(
            channel=SupportConversation.Channel.WEB,
            user=user,
        )
        SupportConversation.objects.create(
            channel=SupportConversation.Channel.WEB,
        )
        self.client.force_authenticate(user=user)

        response = self.client.get('/api/support/conversations/mine/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [entry['conversation_id'] for entry in response.data['results']],
            [str(owned.pk)],
        )

    def test_handoff_requires_consent_and_creates_support_queue_item(self):
        no_consent = self.client.post(
            '/api/support/human-handoff/',
            {
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'subject': 'Order question',
                'details': 'I need help with my recent order.',
                'consent': False,
            },
            format='json',
        )
        self.assertEqual(no_consent.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(SupportRequest.objects.count(), 0)

        invalid_phone = self.client.post(
            '/api/support/human-handoff/',
            {
                'name': 'Taylor',
                'email': 'taylor@example.com',
                'phone': 'not-a-number',
                'subject': 'Order question',
                'details': 'I need help with my recent order.',
                'consent': True,
            },
            format='json',
        )
        self.assertEqual(invalid_phone.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(SupportRequest.objects.count(), 0)

        response = self.client.post(
            '/api/support/human-handoff/',
            {
                'name': 'Taylor',
                'email': 'Taylor@example.com',
                'subject': 'Order question',
                'details': 'I need help with my recent order.',
                'consent': True,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        support_request = SupportRequest.objects.get()
        self.assertEqual(support_request.customer_email, 'taylor@example.com')
        self.assertEqual(support_request.status, SupportRequest.Status.NEW)
        self.assertIsNotNone(support_request.consented_at)
        self.assertEqual(
            support_request.conversation.status,
            SupportConversation.Status.WAITING_HUMAN,
        )
        self.assertTrue(response.data['access_token'])

    @patch(
        'apps.support.views.create_live_session',
        return_value={'sdp': 'v=0\r\na=answer\r\n', 'session_id': 'live_123'},
    )
    def test_voice_session_returns_only_sdp_and_persisted_call_id(self, create_session):
        response = self.client.post(
            '/api/support/voice/session/',
            {'sdp': 'v=0\r\na=offer\r\n', 'transcript_consent': True},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['sdp'], 'v=0\r\na=answer\r\n')
        self.assertNotIn('api_key', response.data)
        voice_call = VoiceCall.objects.get()
        self.assertEqual(voice_call.status, VoiceCall.Status.ACTIVE)
        self.assertTrue(voice_call.transcript_consent)
        create_session.assert_called_once()
        self.assertEqual(create_session.call_args.args[0], 'v=0\r\na=offer')
        self.assertEqual(create_session.call_args.kwargs['query'], '')
        self.assertEqual(create_session.call_args.kwargs['conversation_history'], [])

    @patch(
        'apps.support.views.create_live_session',
        return_value={'sdp': 'v=0\r\na=answer\r\n', 'session_id': 'live_456'},
    )
    def test_transcript_is_saved_only_after_explicit_consent(self, _create_session):
        created = self.client.post(
            '/api/support/conversations/',
            {},
            format='json',
        )
        call = self.client.post(
            '/api/support/voice/session/',
            {
                'sdp': 'v=0\r\na=offer\r\n',
                'conversation_id': created.data['conversation_id'],
                'access_token': created.data['access_token'],
                'transcript_consent': True,
            },
            format='json',
        )
        response = self.client.post(
            '/api/support/voice/session/end/',
            {
                'conversation_id': created.data['conversation_id'],
                'access_token': created.data['access_token'],
                'call_id': call.data['call_id'],
                'status': 'completed',
                'transcript': [
                    {'speaker': 'customer', 'content': 'I have a product question.'},
                    {'speaker': 'assistant', 'content': 'I can help with that.'},
                ],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(CallTranscript.objects.count(), 2)
        duplicate = self.client.post(
            '/api/support/voice/session/end/',
            {
                'conversation_id': created.data['conversation_id'],
                'access_token': created.data['access_token'],
                'call_id': call.data['call_id'],
                'status': 'completed',
                'transcript': [
                    {'speaker': 'customer', 'content': 'This duplicate should not save.'},
                ],
            },
            format='json',
        )
        self.assertEqual(duplicate.status_code, status.HTTP_200_OK)
        self.assertEqual(CallTranscript.objects.count(), 2)

    @patch(
        'apps.support.views.create_live_session',
        return_value={'sdp': 'v=0\r\na=answer\r\n', 'session_id': 'live_789'},
    )
    def test_transcript_is_not_saved_without_consent(self, _create_session):
        call = self.client.post(
            '/api/support/voice/session/',
            {'sdp': 'v=0\r\na=offer\r\n'},
            format='json',
        )
        response = self.client.post(
            '/api/support/voice/session/end/',
            {
                'conversation_id': call.data['conversation_id'],
                'access_token': call.data['access_token'],
                'call_id': call.data['call_id'],
                'status': 'completed',
                'transcript': [
                    {'speaker': 'customer', 'content': 'Do not persist this.'},
                ],
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(CallTranscript.objects.count(), 0)

    @patch('apps.support.views.check_ollama_health', create=True)
    def test_health_reports_channel_readiness_without_secrets(self, _legacy_mock):
        response = self.client.get('/api/support/health/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['channels']['website_chat'])
        self.assertTrue(response.data['channels']['human_handoff'])
        self.assertNotIn('OPENAI_API_KEY', response.data)
        self.assertIn('csrf_token', response.data)

    @staticmethod
    def _create_user(email):
        from django.contrib.auth import get_user_model

        return get_user_model().objects.create_user(
            username=email.split('@')[0],
            email=email,
            password='test-password-not-real',
        )


@override_settings(
    OPENAI_API_KEY='test-openai-key',
    OPENAI_API_BASE_URL='https://api.openai.test/v1',
    OPENAI_CHAT_MODEL='gpt-test',
    OPENAI_REALTIME_MODEL='gpt-live-test',
    OPENAI_TIMEOUT=25,
    WHATSAPP_APP_SECRET='test-meta-app-secret',
    WHATSAPP_WEBHOOK_VERIFY_TOKEN='test-verify-token',
)
class SupportProviderTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.client.defaults['REMOTE_ADDR'] = '192.0.2.42'
        KnowledgeDocument.objects.create(
            title='Published return policy',
            content='Returns are reviewed individually by the support team.',
            is_published=True,
        )
        KnowledgeDocument.objects.create(
            title='Internal credentials',
            content='This unpublished entry must not be used.',
            is_published=False,
        )

    @patch('apps.support.services.requests.post')
    def test_openai_chat_uses_grounded_context_and_returns_text(self, post):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {
            'choices': [{'message': {'content': 'Returns are reviewed by support.'}}],
        }

        reply = generate_support_reply([
            {'role': 'user', 'content': 'What is the return policy?'},
        ])

        self.assertEqual(reply, 'Returns are reviewed by support.')
        self.assertEqual(post.call_args.args[0], 'https://api.openai.test/v1/chat/completions')
        payload = post.call_args.kwargs['json']
        self.assertEqual(payload['model'], 'gpt-test')
        self.assertIn('Published return policy', payload['messages'][0]['content'])
        self.assertNotIn('Internal credentials', payload['messages'][0]['content'])
        self.assertEqual(post.call_args.kwargs['timeout'], (3, 25))
        self.assertNotIn('test-openai-key', str(payload))

    @override_settings(
        GOOGLE_SHEETS_API_URL='https://script.google.com/macros/s/test/exec',
        GOOGLE_SHEETS_API_SHARED_SECRET='sheet-test-secret',
        GOOGLE_SHEETS_API_TIMEOUT=12,
    )
    @patch('apps.support.google_sheets.requests.post')
    def test_sheets_lookup_signs_query_and_sanitizes_results(self, post):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {
            'ok': True,
            'results': [
                {
                    'category': 'FAQ',
                    'question': 'How are returns handled?',
                    'answer': 'Returns are reviewed individually.',
                    'unapproved_internal_note': 'must be discarded',
                },
                'not-an-object',
            ],
        }

        results = retrieve_google_sheets_context(' How are returns handled? ')

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0],
            {
                'category': 'FAQ',
                'question': 'How are returns handled?',
                'answer': 'Returns are reviewed individually.',
            },
        )
        request = post.call_args.kwargs['json']
        expected_signature = hmac.new(
            b'sheet-test-secret',
            f"{request['timestamp']}.{request['nonce']}.How are returns handled?".encode(),
            hashlib.sha256,
        ).hexdigest()
        self.assertEqual(request['signature'], expected_signature)
        self.assertEqual(request['limit'], 6)
        self.assertEqual(post.call_args.kwargs['timeout'], (3, 12))

    @override_settings(
        GOOGLE_SHEETS_API_URL='https://script.google.com/macros/s/test/exec',
        GOOGLE_SHEETS_API_SHARED_SECRET='sheet-test-secret',
        GOOGLE_SHEETS_API_TIMEOUT=12,
    )
    @patch('apps.support.services.retrieve_google_sheets_context')
    @patch('apps.support.services.requests.post')
    def test_google_sheet_matches_are_included_in_openai_prompt(self, post, sheets):
        sheets.return_value = [{
            'category': 'pricing',
            'name': 'Published service rate',
            'price': 'INR 12000',
        }]
        post.return_value.status_code = 200
        post.return_value.json.return_value = {
            'choices': [{'message': {'content': 'The listed rate is INR 12000.'}}],
        }

        reply = generate_support_reply([
            {'role': 'user', 'content': 'What is the published service rate?'},
        ])

        self.assertEqual(reply, 'The listed rate is INR 12000.')
        self.assertIn(
            'Published service rate',
            post.call_args.kwargs['json']['messages'][0]['content'],
        )
        sheets.assert_called_once_with('What is the published service rate?')

    @patch('apps.support.services.send_whatsapp_text', return_value='wamid.sheet-answer')
    @patch(
        'apps.support.services.retrieve_google_sheets_context',
        return_value=[{
            'category': 'FAQ',
            'name': 'Published support hours',
            'answer': 'Support is available Monday through Friday.',
        }],
    )
    @patch('apps.support.services.requests.post')
    def test_whatsapp_reply_uses_the_same_google_sheets_context(
        self,
        openai_post,
        _sheets,
        send,
    ):
        openai_post.return_value.status_code = 200
        openai_post.return_value.json.return_value = {
            'choices': [{
                'message': {'content': 'Support is available Monday through Friday.'},
            }],
        }

        from .services import process_whatsapp_webhook

        process_whatsapp_webhook({
            'object': 'whatsapp_business_account',
            'entry': [{
                'changes': [{
                    'value': {
                        'messages': [{
                            'from': '15551234567',
                            'id': 'wamid.asking-hours',
                            'type': 'text',
                            'text': {'body': 'When is support available?'},
                        }],
                    },
                }],
            }],
        })

        system_prompt = openai_post.call_args.kwargs['json']['messages'][0]['content']
        self.assertIn('Published support hours', system_prompt)
        self.assertIn('Monday through Friday', system_prompt)
        send.assert_called_once()

    @override_settings(OPENAI_API_KEY='')
    def test_missing_openai_key_fails_with_safe_configuration_message(self):
        with self.assertRaisesRegex(SupportServiceUnavailable, 'not configured'):
            generate_support_reply([{'role': 'user', 'content': 'Hello'}])

    @patch('apps.support.services.requests.post')
    def test_openai_live_session_exchanges_sdp_server_side(self, post):
        post.return_value.status_code = 201
        post.return_value.json.return_value = {
            'id': 'live_session_1',
            'sdp': 'v=0\r\na=answer\r\n',
        }

        session = create_live_session('v=0\r\na=offer\r\n')

        self.assertEqual(session['session_id'], 'live_session_1')
        self.assertEqual(session['sdp'], 'v=0\r\na=answer\r\n')
        self.assertEqual(post.call_args.args[0], 'https://api.openai.test/v1/live/sessions')
        self.assertEqual(
            post.call_args.kwargs['json']['transport']['sdp'],
            'v=0\r\na=offer\r\n',
        )
        self.assertEqual(
            post.call_args.kwargs['headers']['Authorization'],
            'Bearer test-openai-key',
        )

    def test_whatsapp_webhook_subscription_requires_matching_verify_token(self):
        self.assertTrue(
            verify_whatsapp_subscription(
                'subscribe',
                'test-verify-token',
                'challenge-value',
            )
        )
        self.assertFalse(
            verify_whatsapp_subscription('subscribe', 'incorrect', 'challenge-value')
        )
        self.assertFalse(
            verify_whatsapp_subscription('unsubscribe', 'test-verify-token', 'challenge-value')
        )

    def test_whatsapp_signature_uses_hmac_sha256(self):
        body = b'{"object":"whatsapp_business_account"}'
        digest = hmac.new(
            b'test-meta-app-secret',
            body,
            hashlib.sha256,
        ).hexdigest()

        self.assertTrue(verify_whatsapp_signature(body, f'sha256={digest}'))
        self.assertFalse(verify_whatsapp_signature(body, 'sha256=incorrect'))

    @patch('apps.support.services.send_whatsapp_text', return_value='wamid.outbound')
    @patch('apps.support.services.generate_support_reply', return_value='Catalog-grounded answer.')
    def test_signed_webhook_persists_inbound_and_sends_one_reply(self, generate, send):
        payload = {
            'object': 'whatsapp_business_account',
            'entry': [{
                'changes': [{
                    'value': {
                        'contacts': [{
                            'wa_id': '15551234567',
                            'profile': {'name': 'Taylor'},
                        }],
                        'messages': [{
                            'from': '15551234567',
                            'id': 'wamid.inbound',
                            'type': 'text',
                            'text': {'body': 'Tell me about project pricing.'},
                        }],
                    },
                }],
            }],
        }
        raw_body = json.dumps(payload).encode('utf-8')
        digest = hmac.new(
            b'test-meta-app-secret',
            raw_body,
            hashlib.sha256,
        ).hexdigest()

        first = self.client.post(
            '/api/whatsapp/webhook/',
            data=raw_body,
            content_type='application/json',
            HTTP_X_HUB_SIGNATURE_256=f'sha256={digest}',
        )
        duplicate = self.client.post(
            '/api/whatsapp/webhook/',
            data=raw_body,
            content_type='application/json',
            HTTP_X_HUB_SIGNATURE_256=f'sha256={digest}',
        )

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(duplicate.status_code, status.HTTP_200_OK)
        self.assertEqual(SupportConversation.objects.count(), 1)
        self.assertEqual(SupportMessage.objects.count(), 2)
        self.assertEqual(SupportConversation.objects.get().contact_name, 'Taylor')
        generate.assert_called_once()
        send.assert_called_once()

    def test_whatsapp_webhook_rejects_invalid_signature(self):
        response = self.client.post(
            '/api/whatsapp/webhook/',
            data=b'{}',
            content_type='application/json',
            HTTP_X_HUB_SIGNATURE_256='sha256=invalid',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @patch('apps.support.services.send_whatsapp_text', return_value='wamid.handoff')
    @patch('apps.support.services.generate_support_reply')
    def test_whatsapp_human_request_creates_admin_queue_item(self, generate, _send):
        from .services import process_whatsapp_webhook

        process_whatsapp_webhook({
            'object': 'whatsapp_business_account',
            'entry': [{
                'changes': [{
                    'value': {
                        'messages': [{
                            'from': '15551234567',
                            'id': 'wamid.handoff.request',
                            'type': 'text',
                            'text': {'body': 'Please connect me with a human agent.'},
                        }],
                    },
                }],
            }],
        })

        self.assertEqual(SupportRequest.objects.count(), 1)
        self.assertEqual(
            SupportConversation.objects.get().status,
            SupportConversation.Status.WAITING_HUMAN,
        )
        generate.assert_not_called()

    def test_knowledge_context_excludes_unpublished_entries(self):
        context = build_support_context('return policy')

        self.assertEqual(
            [entry['title'] for entry in context['approved_knowledge']],
            ['Published return policy'],
        )
