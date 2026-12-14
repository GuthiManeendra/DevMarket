import hashlib
import hmac
import json
import logging
import secrets
import time

import requests
from django.conf import settings

from .exceptions import SupportServiceUnavailable

logger = logging.getLogger(__name__)

RESULT_FIELDS = (
    'category',
    'name',
    'question',
    'answer',
    'description',
    'price',
    'contact',
    'keywords',
)


def retrieve_google_sheets_context(query):
    endpoint = settings.GOOGLE_SHEETS_API_URL
    if not endpoint:
        return []
    secret = settings.GOOGLE_SHEETS_API_SHARED_SECRET
    if not secret:
        raise SupportServiceUnavailable(
            'Google Sheets support knowledge is not configured correctly.'
        )

    query = query.strip()[:500]
    if not query:
        return []

    timestamp = str(int(time.time()))
    nonce = secrets.token_urlsafe(18)
    signed_content = f'{timestamp}.{nonce}.{query}'.encode('utf-8')
    signature = hmac.new(
        secret.encode('utf-8'),
        signed_content,
        hashlib.sha256,
    ).hexdigest()
    try:
        response = requests.post(
            endpoint,
            json={
                'query': query,
                'timestamp': timestamp,
                'nonce': nonce,
                'signature': signature,
                'limit': 6,
            },
            timeout=(3, settings.GOOGLE_SHEETS_API_TIMEOUT),
        )
    except requests.Timeout as error:
        logger.warning('Google Sheets knowledge request timed out.')
        raise SupportServiceUnavailable(
            'Business knowledge is temporarily unavailable. Please try again or request human support.',
            status_code=504,
        ) from error
    except requests.ConnectionError as error:
        logger.warning('Google Sheets knowledge service is unreachable.')
        raise SupportServiceUnavailable(
            'Business knowledge is temporarily unavailable. Please try again or request human support.'
        ) from error
    except requests.RequestException as error:
        logger.warning(
            'Google Sheets knowledge request failed: %s',
            error.__class__.__name__,
        )
        raise SupportServiceUnavailable(
            'Business knowledge is temporarily unavailable. Please request human support.'
        ) from error

    if response.status_code >= 400:
        logger.warning(
            'Google Sheets knowledge endpoint returned HTTP %s.',
            response.status_code,
        )
        raise SupportServiceUnavailable(
            'Business knowledge is temporarily unavailable. Please request human support.'
        )
    try:
        payload = response.json()
    except (ValueError, TypeError) as error:
        logger.warning('Google Sheets knowledge endpoint returned invalid JSON.')
        raise SupportServiceUnavailable(
            'Business knowledge returned an invalid response. Please request human support.',
            status_code=502,
        ) from error
    if not isinstance(payload, dict) or payload.get('ok') is not True:
        logger.warning('Google Sheets knowledge endpoint reported an error.')
        raise SupportServiceUnavailable(
            'Business knowledge is temporarily unavailable. Please request human support.'
        )
    results = payload.get('results')
    if not isinstance(results, list):
        logger.warning('Google Sheets knowledge response has no result list.')
        raise SupportServiceUnavailable(
            'Business knowledge returned an invalid response. Please request human support.',
            status_code=502,
        )

    sanitized = []
    for entry in results[:6]:
        if not isinstance(entry, dict):
            continue
        clean_entry = {}
        for field in RESULT_FIELDS:
            value = entry.get(field, '')
            if isinstance(value, str) and value.strip():
                clean_entry[field] = value.strip()[:1000]
        if clean_entry:
            sanitized.append(clean_entry)
    return sanitized
