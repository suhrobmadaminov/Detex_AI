"""
Detex — Service Health Checks.

Django system checks for verifying that critical external services
(ML microservices, Elasticsearch, Redis) are reachable at startup.

Register in AppConfig.ready() or import from config/urls.py.
"""

from __future__ import annotations

import logging
from typing import Any

from django.conf import settings
from django.core.checks import Error, Warning, register

logger = logging.getLogger('core')


@register('detex')
def check_redis_connection(**kwargs: Any) -> list:
    """Verify Redis is reachable."""
    errors = []
    redis_url = getattr(settings, 'REDIS_URL', None)
    if not redis_url:
        errors.append(
            Warning(
                'REDIS_URL is not configured.',
                hint='Set REDIS_URL in your environment. Caching and Celery will not function.',
                id='detex.W001',
            )
        )
        return errors

    try:
        import redis
        client = redis.from_url(redis_url, socket_connect_timeout=5)
        client.ping()
        logger.info('Health check: Redis OK')
    except Exception as exc:
        errors.append(
            Warning(
                f'Cannot connect to Redis ({type(exc).__name__}).',
                hint='Ensure Redis is running and REDIS_URL is correct.',
                id='detex.W002',
            )
        )
    return errors


@register('detex')
def check_elasticsearch_connection(**kwargs: Any) -> list:
    """Verify Elasticsearch is reachable."""
    errors = []
    es_url = getattr(settings, 'ELASTICSEARCH_URL', None)
    if not es_url:
        errors.append(
            Warning(
                'ELASTICSEARCH_URL is not configured.',
                hint='Set ELASTICSEARCH_URL. Plagiarism checking and internet text search will not function.',
                id='detex.W003',
            )
        )
        return errors

    try:
        from elasticsearch import Elasticsearch
        client = Elasticsearch(es_url, request_timeout=5)
        if not client.ping():
            raise ConnectionError('Elasticsearch ping failed')
        logger.info('Health check: Elasticsearch OK')
    except ImportError:
        errors.append(
            Warning(
                'elasticsearch-py package not installed.',
                hint='Install with: pip install elasticsearch',
                id='detex.W004',
            )
        )
    except Exception as exc:
        errors.append(
            Warning(
                f'Cannot connect to Elasticsearch ({type(exc).__name__}).',
                hint='Ensure Elasticsearch is running and ELASTICSEARCH_URL is correct.',
                id='detex.W005',
            )
        )
    return errors


@register('detex')
def check_ml_services(**kwargs: Any) -> list:
    """Verify ML microservices are reachable."""
    errors = []

    services = {
        'detection': getattr(settings, 'ML_DETECTION_SERVICE_URL', None),
        'humanizer': getattr(settings, 'ML_HUMANIZER_SERVICE_URL', None),
        'media': getattr(settings, 'ML_MEDIA_SERVICE_URL', None),
    }

    for idx, (name, url) in enumerate(services.items()):
        if not url:
            errors.append(
                Warning(
                    f'ML_{name.upper()}_SERVICE_URL is not configured.',
                    hint=f'Set ML_{name.upper()}_SERVICE_URL. The {name} feature will use fallback mode.',
                    id=f'detex.W01{idx}',
                )
            )
            continue

        try:
            import httpx
            response = httpx.get(f'{url}/health', timeout=5)
            if response.status_code == 200:
                logger.info('Health check: ML %s service OK', name)
            else:
                errors.append(
                    Warning(
                        f'ML {name} service returned status {response.status_code}.',
                        hint=f'Check the configured URL for the {name} ML service.',
                        id=f'detex.W02{idx}',
                    )
                )
        except Exception as exc:
            errors.append(
                Warning(
                    f'Cannot reach ML {name} service ({type(exc).__name__}).',
                    hint=f'Ensure the {name} ML service is running. Feature will use fallback mode.',
                    id=f'detex.W03{idx}',
                )
            )

    return errors


@register('detex')
def check_stripe_configuration(**kwargs: Any) -> list:
    """Verify Stripe API key is configured."""
    errors = []
    stripe_key = getattr(settings, 'STRIPE_SECRET_KEY', None)
    if not stripe_key:
        errors.append(
            Warning(
                'STRIPE_SECRET_KEY is not configured.',
                hint='Set STRIPE_SECRET_KEY. Payment processing will not function.',
                id='detex.W040',
            )
        )
    webhook_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', None)
    if not webhook_secret:
        errors.append(
            Warning(
                'STRIPE_WEBHOOK_SECRET is not configured.',
                hint='Set STRIPE_WEBHOOK_SECRET. Webhook verification will fail.',
                id='detex.W041',
            )
        )
    return errors
