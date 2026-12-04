"""
Detex — Stripe Service.

Handles Stripe customer creation, subscription management,
payment processing, and webhook event handling.
"""

from __future__ import annotations

import logging
from typing import Any

import stripe
from django.conf import settings

logger = logging.getLogger('apps')


class StripeService:
    """Interface for Stripe subscription and payment operations."""

    def __init__(self) -> None:
        stripe.api_key = settings.STRIPE_SECRET_KEY

    def create_customer(self, user) -> str:
        """
        Create a Stripe Customer for first-time subscribers.

        Args:
            user: User model instance.

        Returns:
            Stripe Customer ID string.
        """
        customer = stripe.Customer.create(
            email=user.email,
            name=user.full_name or user.email,
            metadata={'detex_user_id': str(user.id)},
        )
        logger.info('Stripe customer created: %s for user %s', customer.id, user.email)
        return customer.id

    def create_subscription(self, user, plan, billing_period: str = 'monthly') -> dict[str, Any]:
        """
        Create a Stripe subscription for a user.

        Args:
            user: User model instance.
            plan: Plan model instance.
            billing_period: 'monthly' or 'yearly'.

        Returns:
            Dict with subscription_id, client_secret, and status.
        """
        subscription_obj = user.subscription

        # Ensure Stripe customer exists
        if not subscription_obj.stripe_customer_id:
            customer_id = self.create_customer(user)
            subscription_obj.stripe_customer_id = customer_id
            subscription_obj.save(update_fields=['stripe_customer_id'])
        else:
            customer_id = subscription_obj.stripe_customer_id

        price_id = (
            plan.stripe_price_id_monthly
            if billing_period == 'monthly'
            else plan.stripe_price_id_yearly
        )

        if not price_id:
            raise ValueError(f'No Stripe price ID configured for plan {plan.name} ({billing_period})')

        subscription = stripe.Subscription.create(
            customer=customer_id,
            items=[{'price': price_id}],
            payment_behavior='default_incomplete',
            expand=['latest_invoice.payment_intent'],
            metadata={
                'detex_user_id': str(user.id),
                'plan': plan.name,
                'billing_period': billing_period,
            },
        )

        logger.info(
            'Stripe subscription created: %s for user %s (plan=%s)',
            subscription.id, user.email, plan.name,
        )

        return {
            'subscription_id': subscription.id,
            'client_secret': subscription.latest_invoice.payment_intent.client_secret,
            'status': subscription.status,
        }

    def cancel_subscription(self, stripe_subscription_id: str) -> None:
        """
        Cancel a subscription at the end of the current billing period.

        Args:
            stripe_subscription_id: Stripe subscription ID.
        """
        stripe.Subscription.modify(
            stripe_subscription_id,
            cancel_at_period_end=True,
        )
        logger.info('Stripe subscription canceled: %s', stripe_subscription_id)

    def upgrade_subscription(self, stripe_subscription_id: str, new_price_id: str) -> dict:
        """
        Upgrade or downgrade a subscription to a new plan.

        Args:
            stripe_subscription_id: Current Stripe subscription ID.
            new_price_id: New Stripe price ID.

        Returns:
            Updated subscription data.
        """
        subscription = stripe.Subscription.retrieve(stripe_subscription_id)
        updated = stripe.Subscription.modify(
            stripe_subscription_id,
            items=[{
                'id': subscription['items']['data'][0].id,
                'price': new_price_id,
            }],
            proration_behavior='create_prorations',
        )
        logger.info('Stripe subscription upgraded: %s → price %s', stripe_subscription_id, new_price_id)
        return {'subscription_id': updated.id, 'status': updated.status}

    def process_webhook(self, payload: bytes, sig_header: str) -> dict[str, str]:
        """
        Process a Stripe webhook event.

        Args:
            payload: Raw request body bytes.
            sig_header: Stripe-Signature header value.

        Returns:
            Dict with status and event_type.
        """
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET,
            )
        except stripe.error.SignatureVerificationError:
            raise ValueError('Invalid Stripe webhook signature')

        event_type = event['type']
        event_data = event['data']['object']

        handler_map = {
            'invoice.paid': self._handle_invoice_paid,
            'invoice.payment_failed': self._handle_payment_failed,
            'customer.subscription.deleted': self._handle_subscription_deleted,
            'customer.subscription.updated': self._handle_subscription_updated,
        }

        handler = handler_map.get(event_type)
        if handler:
            handler(event_data)
            logger.info('Stripe webhook processed: %s', event_type)
        else:
            logger.debug('Unhandled Stripe webhook event: %s', event_type)

        return {'status': 'processed', 'event_type': event_type}

    def _handle_invoice_paid(self, invoice: dict) -> None:
        """Handle successful invoice payment — renew subscription (idempotent)."""
        from apps.billing.models import Payment, Subscription

        customer_id = invoice.get('customer', '')
        invoice_id = invoice.get('id', '')

        # Idempotency: skip if this invoice was already processed
        if invoice_id and Payment.objects.filter(stripe_invoice_id=invoice_id).exists():
            logger.info('Invoice %s already processed — skipping duplicate webhook', invoice_id)
            return

        try:
            sub = Subscription.objects.get(stripe_customer_id=customer_id)
            sub.status = 'active'
            sub.save(update_fields=['status'])

            Payment.objects.create(
                user=sub.user,
                subscription=sub,
                amount=invoice.get('amount_paid', 0) / 100,
                currency=invoice.get('currency', 'usd').upper(),
                payment_method='stripe',
                status='completed',
                stripe_invoice_id=invoice_id,
            )
        except Subscription.DoesNotExist:
            logger.warning('No subscription found for Stripe customer: %s', customer_id)

    def _handle_payment_failed(self, invoice: dict) -> None:
        """Handle failed payment — mark subscription as past_due."""
        from apps.billing.models import Subscription

        customer_id = invoice.get('customer', '')
        try:
            sub = Subscription.objects.get(stripe_customer_id=customer_id)
            sub.status = 'past_due'
            sub.save(update_fields=['status'])
        except Subscription.DoesNotExist:
            pass

    def _handle_subscription_deleted(self, subscription: dict) -> None:
        """Handle subscription cancellation — revert to free plan."""
        from apps.billing.models import Plan, Subscription

        stripe_sub_id = subscription.get('id', '')
        try:
            sub = Subscription.objects.get(stripe_subscription_id=stripe_sub_id)
            free_plan = Plan.objects.get(name='free')
            sub.plan = free_plan
            sub.status = 'active'
            sub.stripe_subscription_id = ''
            sub.cancel_at_period_end = False
            sub.save()
        except (Subscription.DoesNotExist, Plan.DoesNotExist):
            pass

    def _handle_subscription_updated(self, subscription: dict) -> None:
        """Handle subscription update — sync status and plan."""
        from apps.billing.models import Subscription

        stripe_sub_id = subscription.get('id', '')
        try:
            sub = Subscription.objects.get(stripe_subscription_id=stripe_sub_id)
            sub.status = subscription.get('status', sub.status)
            sub.cancel_at_period_end = subscription.get('cancel_at_period_end', False)
            sub.save(update_fields=['status', 'cancel_at_period_end'])
        except Subscription.DoesNotExist:
            pass
