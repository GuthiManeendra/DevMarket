import json
import logging

import requests
from django.conf import settings

from apps.portfolios.models import PortfolioTemplate
from apps.products.models import Project

from .prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class AssistantUnavailable(Exception):
    pass


def _catalog_context():
    projects = Project.objects.filter(
        is_active=True,
        publication_status=Project.PublicationStatus.PUBLISHED,
    ).select_related('category').order_by('-is_featured', '-created_at')[:30]
    portfolios = PortfolioTemplate.objects.filter(
        is_active=True,
        publication_status=PortfolioTemplate.PublicationStatus.PUBLISHED,
    ).select_related('category').order_by('-is_featured', '-created_at')[:20]

    return {
        'projects': [
            {
                'title': project.title,
                'slug': project.slug,
                'category': project.category.name,
                'description': project.short_description,
                'price': str(project.price),
                'currency': 'INR',
                'technologies': project.technologies[:8],
                'path': f'/projects/{project.slug}',
            }
            for project in projects
        ],
        'portfolios': [
            {
                'title': portfolio.title,
                'slug': portfolio.slug,
                'type': portfolio.get_portfolio_type_display(),
                'description': portfolio.short_description,
                'price': str(portfolio.base_price),
                'currency': portfolio.currency,
                'technologies': (
                    [portfolio.frontend_technology, *portfolio.frameworks[:6]]
                ),
                'path': f'/portfolios/{portfolio.slug}',
            }
            for portfolio in portfolios
        ],
    }


def generate_reply(messages):
    api_key = getattr(settings, 'AI_AGENT_API_KEY', '')
    if not api_key:
        raise AssistantUnavailable('The AI assistant is not configured.')

    endpoint = getattr(
        settings,
        'AI_AGENT_API_URL',
        'https://api.openai.com/v1/chat/completions',
    )
    payload = {
        'model': getattr(settings, 'AI_AGENT_MODEL', 'gpt-4o-mini'),
        'messages': [
            {
                'role': 'system',
                'content': (
                    f'{SYSTEM_PROMPT}\n\n'
                    f'{json.dumps(_catalog_context(), ensure_ascii=False)}'
                ),
            },
            *messages[-12:],
        ],
        'temperature': 0.4,
        'max_tokens': 500,
    }

    try:
        response = requests.post(
            endpoint,
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
            },
            json=payload,
            timeout=(3, 25),
        )
        response.raise_for_status()
    except requests.RequestException as error:
        logger.warning('AI provider request failed: %s', error.__class__.__name__)
        raise AssistantUnavailable('The AI assistant is temporarily unavailable.') from error

    try:
        reply = response.json()['choices'][0]['message']['content']
    except (ValueError, KeyError, IndexError, TypeError) as error:
        logger.warning('AI provider returned an invalid response.')
        raise AssistantUnavailable('The AI assistant returned an invalid response.') from error

    if not isinstance(reply, str) or not reply.strip():
        logger.warning('AI provider returned an empty response.')
        raise AssistantUnavailable('The AI assistant returned an empty response.')
    return reply.strip()
