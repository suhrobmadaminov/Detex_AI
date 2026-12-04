"""
Detex — Click Payment Service (Uzbekistan).

Implements the Click Merchant API protocol for processing
mobile payments in Uzbekistan via Click app.
"""

from __future__ import annotations

import hashlib
import logging
from typing import Any

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger('apps')


class ClickService:
    """
    Service for Click payment processing (Uzbekistan mobile payments).

    Implements the Click SHOP-API protocol:
    - Prepare: validate and prepare payment
    - Complete: finalize payment after user confirmation
    """

    def __init__(self) -> None:
        self.merchant_id = settings.CLICK_MERCHANT_ID
        self.secret_key = settings.CLICK_SECRET_KEY
        self.service_id = getattr(settings, 'CLICK_SERVICE_ID', '')

    def verify_signature(self, data: dict[str, Any], action: int) -> bool:
        """
        Verify Click request signature.

        The signature is MD5 hash of:
        click_trans_id + service_id + secret_key + merchant_trans_id + amount + action + sign_time

        Args:
            data: Click request data.
            action: 0 for prepare, 1 for complete.

        Returns:
            True if signature is valid.
        """
        sign_string = (
            f"{data.get('click_trans_id', '')}"
            f"{data.get('service_id', '')}"
            f"{self.secret_key}"
            f"{data.get('merchant_trans_id', '')}"
            f"{data.get('amount', '')}"
            f"{action}"
            f"{data.get('sign_time', '')}"
        )

        computed = hashlib.md5(sign_string.encode()).hexdigest()
        return computed == data.get('sign_string', '')

    def prepare_payment(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Prepare a Click payment (Step 1).

        Called when user initiates payment via Click app.
        Validates the order and creates a pending payment record.

        Args:
            data: Click prepare request data.

        Returns:
            Response dict with click_trans_id and merchant_prepare_id.
        """
        click_trans_id = data.get('click_trans_id', '')
        merchant_trans_id = data.get('merchant_trans_id', '')
        amount = float(data.get('amount', 0))

        # Verify signature
        if not self.verify_signature(data, action=0):
            logger.warning('Click prepare: invalid signature for trans %s', click_trans_id)
            return {
                'click_trans_id': click_trans_id,
                'merchant_trans_id': merchant_trans_id,
                'error': -1,
                'error_note': 'Invalid signature',
            }

        # Parse merchant_trans_id (format: "user_id:plan_id")
        parts = merchant_trans_id.split(':')
        if len(parts) != 2:
            return {
                'click_trans_id': click_trans_id,
                'merchant_trans_id': merchant_trans_id,
                'error': -5,
                'error_note': 'Invalid order format',
            }

        user_id, plan_id = parts

        from apps.accounts.models import User
        from apps.billing.models import Payment, Plan

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return {
                'click_trans_id': click_trans_id,
                'merchant_trans_id': merchant_trans_id,
                'error': -5,
                'error_note': 'User not found',
            }

        try:
            plan = Plan.objects.get(id=plan_id, is_active=True)
        except Plan.DoesNotExist:
            return {
                'click_trans_id': click_trans_id,
                'merchant_trans_id': merchant_trans_id,
                'error': -5,
                'error_note': 'Plan not found',
            }

        # Idempotency: check if this click_trans_id was already processed
        existing = Payment.objects.filter(
            metadata__click_trans_id=click_trans_id,
        ).first()
        if existing is not None:
            logger.info('Click prepare: duplicate trans=%s, returning existing payment=%s', click_trans_id, existing.id)
            return {
                'click_trans_id': click_trans_id,
                'merchant_trans_id': merchant_trans_id,
                'merchant_prepare_id': str(existing.id),
                'error': 0,
                'error_note': 'Success',
            }

        payment = Payment.objects.create(
            user=user,
            amount=amount,
            currency='UZS',
            payment_method='click',
            status='pending',
            metadata={
                'click_trans_id': click_trans_id,
                'plan_id': plan_id,
                'merchant_trans_id': merchant_trans_id,
            },
        )

        logger.info('Click prepare: trans=%s, user=%s, amount=%.2f', click_trans_id, user_id, amount)

        return {
            'click_trans_id': click_trans_id,
            'merchant_trans_id': merchant_trans_id,
            'merchant_prepare_id': str(payment.id),
            'error': 0,
            'error_note': 'Success',
        }

    def complete_payment(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Complete a Click payment (Step 2).

        Called after user confirms payment in Click app.

        Args:
            data: Click complete request data.

        Returns:
            Response dict with completion status.
        """
        click_trans_id = data.get('click_trans_id', '')
        merchant_trans_id = data.get('merchant_trans_id', '')
        merchant_prepare_id = data.get('merchant_prepare_id', '')
        error = int(data.get('error', 0))

        # Verify signature
        if not self.verify_signature(data, action=1):
            logger.warning('Click complete: invalid signature for trans %s', click_trans_id)
            return {
                'click_trans_id': click_trans_id,
                'merchant_trans_id': merchant_trans_id,
                'error': -1,
                'error_note': 'Invalid signature',
            }

        from apps.billing.models import Payment, Plan, Subscription

        try:
            payment = Payment.objects.get(id=merchant_prepare_id, status='pending')
        except Payment.DoesNotExist:
            return {
                'click_trans_id': click_trans_id,
                'merchant_trans_id': merchant_trans_id,
                'error': -6,
                'error_note': 'Transaction not found',
            }

        if error < 0:
            # Payment cancelled by user
            payment.status = 'failed'
            payment.metadata['click_error'] = error
            payment.save(update_fields=['status', 'metadata'])

            logger.info('Click payment cancelled: trans=%s, error=%d', click_trans_id, error)

            return {
                'click_trans_id': click_trans_id,
                'merchant_trans_id': merchant_trans_id,
                'merchant_confirm_id': str(payment.id),
                'error': 0,
                'error_note': 'Cancelled',
            }

        # Payment successful
        payment.status = 'completed'
        payment.save(update_fields=['status'])

        # Activate subscription
        plan_id = payment.metadata.get('plan_id')
        if plan_id:
            try:
                plan = Plan.objects.get(id=plan_id)
                subscription, _ = Subscription.objects.get_or_create(user=payment.user)
                subscription.plan = plan
                subscription.status = 'active'
                subscription.save(update_fields=['plan', 'status'])
            except Plan.DoesNotExist:
                pass

        logger.info('Click payment completed: trans=%s', click_trans_id)

        return {
            'click_trans_id': click_trans_id,
            'merchant_trans_id': merchant_trans_id,
            'merchant_confirm_id': str(payment.id),
            'error': 0,
            'error_note': 'Success',
        }

    def check_status(self, click_trans_id: str) -> dict[str, Any]:
        """
        Check the status of a Click payment.

        Args:
            click_trans_id: Click transaction ID.

        Returns:
            Payment status dict.
        """
        from apps.billing.models import Payment

        try:
            payment = Payment.objects.get(metadata__click_trans_id=click_trans_id)
            return {
                'payment_id': str(payment.id),
                'status': payment.status,
                'amount': float(payment.amount),
            }
        except Payment.DoesNotExist:
            return {'error': 'Payment not found'}
