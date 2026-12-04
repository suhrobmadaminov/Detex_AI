"""
Detex — Payme Payment Service (Uzbekistan).

Implements the Payme Merchant API protocol for processing
UzCard and Humo card payments in Uzbekistan.
"""

from __future__ import annotations

import base64
import hashlib
import logging
from typing import Any

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger('apps')


class PaymeService:
    """
    Service for Payme payment processing (Uzbekistan).

    Implements the Payme Merchant API v0.7 protocol:
    - CheckPerformTransaction: validate order before payment
    - CreateTransaction: initialize payment
    - PerformTransaction: complete payment
    - CheckTransaction: check payment status
    - CancelTransaction: cancel/refund payment
    """

    def __init__(self) -> None:
        self.merchant_id = settings.PAYME_MERCHANT_ID
        self.secret_key = settings.PAYME_SECRET_KEY

    def verify_auth(self, authorization: str) -> bool:
        """
        Verify Payme Basic authentication header.

        Args:
            authorization: Base64-encoded "Paycom:{merchant_key}" string.

        Returns:
            True if authentication is valid.
        """
        try:
            if not authorization.startswith('Basic '):
                return False
            decoded = base64.b64decode(authorization[6:]).decode('utf-8')
            expected = f'Paycom:{self.secret_key}'
            return decoded == expected
        except Exception:
            return False

    def check_perform_transaction(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Validate that a transaction can be performed.

        Args:
            params: Payme request params with account and amount.

        Returns:
            Result dict with allow flag.
        """
        account = params.get('account', {})
        user_id = account.get('user_id')
        plan_id = account.get('plan_id')
        amount = params.get('amount', 0)

        from apps.accounts.models import User
        from apps.billing.models import Plan

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return {'error': {'code': -31050, 'message': {'ru': 'Пользователь не найден', 'en': 'User not found'}}}

        try:
            plan = Plan.objects.get(id=plan_id, is_active=True)
        except Plan.DoesNotExist:
            return {'error': {'code': -31050, 'message': {'ru': 'План не найден', 'en': 'Plan not found'}}}

        expected_amount = int(plan.price_monthly * 100)  # Payme uses tiyin (1/100 sum)
        if amount != expected_amount:
            return {'error': {'code': -31001, 'message': {'ru': 'Неверная сумма', 'en': 'Invalid amount'}}}

        logger.info('Payme CheckPerformTransaction: user=%s, plan=%s, amount=%d', user_id, plan_id, amount)
        return {'result': {'allow': True}}

    def create_transaction(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Create a new Payme transaction.

        Args:
            params: Payme request params with id, time, amount, account.

        Returns:
            Result dict with create_time and transaction state.
        """
        transaction_id = params.get('id')
        create_time = params.get('time')
        amount = params.get('amount', 0)
        account = params.get('account', {})

        from apps.billing.models import Payment

        payment = Payment.objects.create(
            user_id=account.get('user_id'),
            amount=amount / 100,  # Convert tiyin to sum
            currency='UZS',
            payment_method='payme',
            status='pending',
            metadata={
                'payme_transaction_id': transaction_id,
                'payme_create_time': create_time,
                'plan_id': account.get('plan_id'),
            },
        )

        logger.info('Payme CreateTransaction: %s, amount=%d', transaction_id, amount)

        return {
            'result': {
                'create_time': create_time,
                'transaction': str(payment.id),
                'state': 1,  # Created
            }
        }

    def perform_transaction(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Complete a Payme transaction (payment confirmed).

        Args:
            params: Payme request params with id.

        Returns:
            Result dict with perform_time and state.
        """
        transaction_id = params.get('id')

        from apps.billing.models import Payment, Plan, Subscription

        try:
            payment = Payment.objects.get(
                metadata__payme_transaction_id=transaction_id,
                status='pending',
            )
        except Payment.DoesNotExist:
            return {'error': {'code': -31003, 'message': {'ru': 'Транзакция не найдена', 'en': 'Transaction not found'}}}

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

        perform_time = int(timezone.now().timestamp() * 1000)

        logger.info('Payme PerformTransaction: %s completed', transaction_id)

        return {
            'result': {
                'transaction': str(payment.id),
                'perform_time': perform_time,
                'state': 2,  # Completed
            }
        }

    def cancel_transaction(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Cancel a Payme transaction.

        Args:
            params: Payme request params with id and reason.

        Returns:
            Result dict with cancel_time and state.
        """
        transaction_id = params.get('id')
        reason = params.get('reason', 0)

        from apps.billing.models import Payment

        try:
            payment = Payment.objects.get(metadata__payme_transaction_id=transaction_id)
        except Payment.DoesNotExist:
            return {'error': {'code': -31003, 'message': {'ru': 'Транзакция не найдена', 'en': 'Transaction not found'}}}

        payment.status = 'refunded'
        payment.metadata['cancel_reason'] = reason
        payment.save(update_fields=['status', 'metadata'])

        cancel_time = int(timezone.now().timestamp() * 1000)

        logger.info('Payme CancelTransaction: %s, reason=%d', transaction_id, reason)

        return {
            'result': {
                'transaction': str(payment.id),
                'cancel_time': cancel_time,
                'state': -1 if payment.status == 'pending' else -2,
            }
        }

    def check_transaction(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Check the status of a Payme transaction.

        Args:
            params: Payme request params with id.

        Returns:
            Result dict with transaction state.
        """
        transaction_id = params.get('id')

        from apps.billing.models import Payment

        try:
            payment = Payment.objects.get(metadata__payme_transaction_id=transaction_id)
        except Payment.DoesNotExist:
            return {'error': {'code': -31003, 'message': {'ru': 'Транзакция не найдена', 'en': 'Transaction not found'}}}

        state_map = {'pending': 1, 'completed': 2, 'failed': -1, 'refunded': -2}
        state = state_map.get(payment.status, 0)

        return {
            'result': {
                'create_time': payment.metadata.get('payme_create_time', 0),
                'transaction': str(payment.id),
                'state': state,
            }
        }

    def process_request(self, data: dict[str, Any], authorization: str) -> dict[str, Any]:
        """
        Main entry point for Payme webhook requests.

        Routes requests to the appropriate handler based on the method field.

        Args:
            data: JSON-RPC request body.
            authorization: HTTP Authorization header.

        Returns:
            JSON-RPC response dict.
        """
        if not self.verify_auth(authorization):
            return {'error': {'code': -32504, 'message': 'Unauthorized'}}

        method = data.get('method', '')
        params = data.get('params', {})
        request_id = data.get('id')

        handlers = {
            'CheckPerformTransaction': self.check_perform_transaction,
            'CreateTransaction': self.create_transaction,
            'PerformTransaction': self.perform_transaction,
            'CancelTransaction': self.cancel_transaction,
            'CheckTransaction': self.check_transaction,
        }

        handler = handlers.get(method)
        if not handler:
            return {'id': request_id, 'error': {'code': -32601, 'message': f'Method not found: {method}'}}

        result = handler(params)
        result['id'] = request_id
        return result
