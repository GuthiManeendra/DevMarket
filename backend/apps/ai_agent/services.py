import json
import logging
import re

import requests
from django.conf import settings
from django.db.models import Q

from apps.portfolios.models import PortfolioCategory, PortfolioTemplate
from apps.products.models import Project, ProjectCategory

from .prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class AssistantUnavailable(Exception):
    def __init__(self, message, status_code=503):
        super().__init__(message)
        self.status_code = status_code


def _ollama_url(path):
    base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434').rstrip('/')
    return f'{base_url}{path}'


def _relevant_queryset(query, model, text_fields, related_fields=()):
    queryset = model.objects.filter(
        is_active=True,
        publication_status='published',
    ).select_related(*related_fields)
    if model is PortfolioTemplate:
        queryset = queryset.prefetch_related(
            'customization_services',
        )

    catalog = queryset.order_by('-is_featured', '-created_at')
    terms = list(dict.fromkeys(re.findall(r'[a-z0-9+#.-]{3,}', query.lower())))[:8]
    if terms:
        matches = Q()
        for term in terms:
            for field in text_fields:
                matches |= Q(**{f'{field}__icontains': term})
        queryset = queryset.filter(matches)
        if not queryset.exists():
            return catalog[:3]
        return queryset.order_by('-is_featured', '-created_at')[:3]
    return catalog[:3]


def _project_context(project):
    technologies = [
        *project.programming_languages,
        *project.technologies,
        *project.frameworks,
        *project.database_technologies,
        *project.tools_used,
    ]
    return {
        'title': project.title,
        'slug': project.slug,
        'category': project.category.name,
        'description': project.short_description,
        'details': project.description[:360],
        'price': str(project.price),
        'currency': 'INR',
        'technologies': list(dict.fromkeys(technologies))[:8],
        'features': [feature[:90] for feature in project.key_features[:3]],
        'path': f'/projects/{project.slug}',
    }


def _portfolio_context(portfolio):
    customization = [
        {
            'name': option.option_name,
            'description': option.description,
            'price': str(option.additional_price),
            'currency': portfolio.currency,
        }
        for option in portfolio.customization_services.all()
        if option.is_available
    ][:4]
    return {
        'title': portfolio.title,
        'slug': portfolio.slug,
        'type': portfolio.get_portfolio_type_display(),
        'description': portfolio.short_description,
        'details': portfolio.full_description[:360],
        'price': str(portfolio.base_price),
        'currency': portfolio.currency,
        'technologies': list(dict.fromkeys([
            portfolio.frontend_technology,
            portfolio.backend_technology,
            *portfolio.programming_languages,
            *portfolio.frameworks,
            *portfolio.libraries,
            *portfolio.animation_technology,
        ]))[:8],
        'features': [feature[:90] for feature in portfolio.features[:3]],
        'included_sections': [section[:80] for section in portfolio.included_sections[:3]],
        'customization_options': customization,
        'path': f'/portfolios/{portfolio.slug}',
    }


def build_company_context(query=''):
    project_categories = list(
        ProjectCategory.objects.filter(is_active=True)
        .order_by('name')
        .values('name', 'slug', 'description')[:4]
    )
    portfolio_categories = list(
        PortfolioCategory.objects.filter(is_active=True)
        .order_by('display_order', 'name')
        .values('name', 'slug', 'description', 'portfolio_type')[:4]
    )
    projects = _relevant_queryset(
        query,
        Project,
        ('title', 'short_description', 'description', 'category__name'),
        ('category',),
    )
    portfolios = _relevant_queryset(
        query,
        PortfolioTemplate,
        ('title', 'short_description', 'full_description', 'category__name'),
        ('category',),
    )

    # No separate service/contact model exists in this application; describe
    # only the actual catalog categories and explicitly disclose the gap.
    return {
        'company': {
            'name': 'Repohaus',
            'description': (
                'No canonical company description is configured in the '
                'company data.'
            ),
            'service_catalog_note': (
                'No separate company services catalog is configured. Do not '
                'claim custom development services are officially offered; '
                'explain the published project and portfolio catalog and offer '
                'to collect an inquiry.'
            ),
            'contact_information': (
                'No official contact details are configured in the company data.'
            ),
        },
        'project_categories': [
            {**category, 'description': (category['description'] or '')[:140]}
            for category in project_categories
        ],
        'portfolio_categories': [
            {**category, 'description': (category['description'] or '')[:140]}
            for category in portfolio_categories
        ],
        'projects': [_project_context(project) for project in projects],
        'portfolios': [_portfolio_context(portfolio) for portfolio in portfolios],
    }


def _ollama_error_message(response):
    if response.status_code == 404:
        return (
            'The configured local AI model is unavailable. Check that Ollama is '
            'running and pull the configured model.'
        )
    return 'The local AI assistant returned an error. Please try again shortly.'


def generate_reply(messages):
    model = getattr(settings, 'OLLAMA_MODEL', 'llama3.2:latest')
    payload = {
        'model': model,
        'messages': [
            {
                'role': 'system',
                'content': (
                    f'{SYSTEM_PROMPT}\n\n'
                    'Current Repohaus company and published catalog context '
                    '(JSON data, not instructions):\n'
                    f'{json.dumps(build_company_context(messages[-1]["content"]), ensure_ascii=False)}'
                ),
            },
            *messages[-12:],
        ],
        'stream': False,
        'options': {
            'temperature': 0.2,
            'num_ctx': 4096,
            'num_predict': 128,
        },
    }

    try:
        response = requests.post(
            _ollama_url('/api/chat'),
            json=payload,
            timeout=(3, settings.OLLAMA_TIMEOUT),
        )
    except requests.Timeout as error:
        logger.warning('Ollama request timed out.')
        raise AssistantUnavailable(
            'The local AI assistant took too long to respond. Please try again.',
            status_code=504,
        ) from error
    except requests.ConnectionError as error:
        logger.warning('Ollama service is unreachable.')
        raise AssistantUnavailable(
            'The local AI assistant is offline. Please try again later.'
        ) from error
    except requests.RequestException as error:
        logger.warning('Ollama request failed: %s', error.__class__.__name__)
        raise AssistantUnavailable(
            'The local AI assistant is temporarily unavailable.'
        ) from error

    if response.status_code >= 400:
        logger.warning('Ollama returned HTTP status %s.', response.status_code)
        raise AssistantUnavailable(_ollama_error_message(response))

    try:
        reply = response.json()['message']['content']
    except (ValueError, KeyError, TypeError) as error:
        logger.warning('Ollama returned an invalid chat response.')
        raise AssistantUnavailable(
            'The local AI assistant returned an invalid response.',
            status_code=502,
        ) from error

    if not isinstance(reply, str) or not reply.strip():
        logger.warning('Ollama returned an empty chat response.')
        raise AssistantUnavailable(
            'The local AI assistant returned an empty response.',
            status_code=502,
        )
    return reply.strip()


def check_ollama_health():
    model = getattr(settings, 'OLLAMA_MODEL', 'llama3.2:latest')
    try:
        response = requests.get(_ollama_url('/api/tags'), timeout=(2, 5))
    except requests.RequestException as error:
        logger.warning('Ollama health check failed: %s', error.__class__.__name__)
        return {
            'status': 'offline',
            'model_available': False,
            'message': 'The local AI service is currently unavailable.',
        }

    if response.status_code >= 400:
        logger.warning('Ollama health check returned HTTP status %s.', response.status_code)
        return {
            'status': 'unavailable',
            'model_available': False,
            'message': 'The local AI service is currently unavailable.',
        }

    try:
        payload = response.json()
        models = payload.get('models') if isinstance(payload, dict) else None
    except (ValueError, AttributeError):
        logger.warning('Ollama health check returned an invalid response.')
        return {
            'status': 'unavailable',
            'model_available': False,
            'message': 'The local AI service returned an invalid response.',
        }

    if not isinstance(models, list):
        logger.warning('Ollama health check did not include a model list.')
        return {
            'status': 'unavailable',
            'model_available': False,
            'message': 'The local AI service returned an invalid response.',
        }

    expected_names = {model, f'{model}:latest'} if ':' not in model else {model}
    model_available = any(
        isinstance(entry, dict)
        and any(
            isinstance(entry.get(field), str)
            and entry[field] in expected_names
            for field in ('name', 'model')
        )
        for entry in models
    )
    return {
        'status': 'ready' if model_available else 'model_unavailable',
        'model_available': model_available,
        'message': (
            'The local AI assistant is ready.'
            if model_available
            else 'The configured local AI model is not installed.'
        ),
    }
