"""
Detex — Billing Webhook Views.

Webhook endpoints for Stripe, Payme, and Click payment processors.
"""

from __future__ import annotations

import base64
import logging

from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

logger = logging.getLogger('apps')


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def stripe_webhook_view(request: Request) -> Response:
    """
    Handle Stripe webhook events.

    Verifies the webhook signature and routes events to the appropriate handler.
    """
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')

    from .services.stripe_service import StripeService
    stripe_service = StripeService()

    try:
        result = stripe_service.process_webhook(payload, sig_header)
        return Response(result, status=200)
    except ValueError as exc:
        logger.error('Stripe webhook verification failed: %s', exc)
        return Response({'error': 'Invalid signature'}, status=400)
    except Exception as exc:
        logger.error('Stripe webhook processing failed: %s', exc)
        return Response({'error': 'Webhook processing failed'}, status=500)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def payme_webhook_view(request: Request) -> Response:
    """
    Handle Payme (Uzbekistan) webhook events.

    Implements the Payme Merchant API protocol for UzCard/Humo payments.
    Verifies the X-Auth header against PAYME_KEY before processing.
    """
    # Verify Payme signature via X-Auth header (Basic auth with merchant key)
    auth_header = request.META.get('HTTP_X_AUTH', '')
    expected_key = getattr(settings, 'PAYME_KEY', '')
    if not expected_key:
        logger.error('Payme webhook: PAYME_KEY not configured')
        return Response({'error': {'code': -32504, 'message': 'Server misconfiguration'}}, status=500)

    # Payme sends the key as a Basic-auth token: base64("Paycom:<key>")
    try:
        expected_token = base64.b64encode(f'Paycom:{expected_key}'.encode()).decode()
    except Exception:
        logger.error('Payme webhook: failed to encode expected key')
        return Response({'error': {'code': -32504, 'message': 'Server misconfiguration'}}, status=500)

    if not auth_header or auth_header != expected_token:
        logger.warning('Payme webhook: invalid X-Auth signature')
        return Response({'error': {'code': -32504, 'message': 'Unauthorized'}}, status=403)

    logger.info('Payme webhook received: %s', request.data)
    return Response({'result': {'allow_retry': True}})


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def click_webhook_view(request: Request) -> Response:
    """
    Handle Click (Uzbekistan) webhook events.

    Implements the Click Merchant API protocol for mobile payments.
    Verifies the sign_string against CLICK_SECRET_KEY before processing.
    """
    # Verify Click signature
    from .services.click_service import ClickService
    click_service = ClickService()

    data = request.data
    action = int(data.get('action', 0))

    if not click_service.verify_signature(data, action):
        logger.warning('Click webhook: invalid signature for trans %s', data.get('click_trans_id', ''))
        return Response({
            'click_trans_id': data.get('click_trans_id', ''),
            'merchant_trans_id': data.get('merchant_trans_id', ''),
            'error': -1,
            'error_note': 'Invalid signature',
        }, status=403)

    logger.info('Click webhook received: %s', data)

    if action == 0:
        result = click_service.prepare_payment(data)
    elif action == 1:
        result = click_service.complete_payment(data)
    else:
        result = {
            'click_trans_id': data.get('click_trans_id', ''),
            'error': -3,
            'error_note': 'Unknown action',
        }

    return Response(result)
