"""
Detex — Billing Views.

API endpoints for plans, subscriptions, payments, invoices,
promo codes, and usage tracking.
"""

from __future__ import annotations

import logging

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Plan, PromoCode
from .serializers import (
    InvoiceSerializer,
    PlanSerializer,
    SubscribeSerializer,
    SubscriptionSerializer,
    UpgradeSerializer,
    UsageSerializer,
)
from .services.stripe_service import StripeService
from .services.usage_tracker import UsageTracker

logger = logging.getLogger('apps')


class PlansListView(APIView):
    """List all available subscription plans."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary='List plans',
        description='Get all available subscription plans with features and pricing.',
        responses={200: PlanSerializer(many=True)},
        tags=['Billing'],
    )
    def get(self, request: Request) -> Response:
        from django.core.cache import cache

        cached = cache.get('cache:plans:all')
        if cached:
            return Response(cached)

        plans = Plan.objects.filter(is_active=True).order_by('sort_order')
        data = PlanSerializer(plans, many=True).data
        cache.set('cache:plans:all', data, timeout=3600)
        return Response(data)


class SubscribeView(APIView):
    """Subscribe to a plan."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Subscribe to plan',
        description='Create a new subscription. Returns Stripe client secret for payment.',
        request=SubscribeSerializer,
        tags=['Billing'],
    )
    def post(self, request: Request) -> Response:
        serializer = SubscribeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        plan = get_object_or_404(Plan, id=serializer.validated_data['plan_id'], is_active=True)
        billing_period = serializer.validated_data['billing_period']

        if plan.name == 'free':
            return Response(
                {'error': {'code': 'VALIDATION_ERROR', 'message': 'Cannot subscribe to the free plan.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        stripe_service = StripeService()
        try:
            result = stripe_service.create_subscription(
                user=request.user,
                plan=plan,
                billing_period=billing_period,
            )
        except Exception as exc:
            logger.error('Subscription creation failed: %s', exc)
            return Response(
                {'error': {'code': 'PAYMENT_FAILED', 'message': str(exc)}},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )

        # Update local subscription
        subscription = request.user.subscription
        subscription.plan = plan
        subscription.billing_period = billing_period
        subscription.stripe_subscription_id = result['subscription_id']
        subscription.status = 'active'
        subscription.save()

        return Response(result, status=status.HTTP_201_CREATED)


class CancelSubscriptionView(APIView):
    """Cancel the current subscription."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Cancel subscription',
        description='Cancel subscription at end of current billing period.',
        tags=['Billing'],
    )
    def post(self, request: Request) -> Response:
        subscription = request.user.subscription

        if subscription.plan.name == 'free':
            return Response(
                {'error': {'code': 'VALIDATION_ERROR', 'message': 'No active paid subscription.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if subscription.stripe_subscription_id:
            stripe_service = StripeService()
            stripe_service.cancel_subscription(subscription.stripe_subscription_id)

        subscription.cancel_at_period_end = True
        from django.utils import timezone
        subscription.canceled_at = timezone.now()
        subscription.save(update_fields=['cancel_at_period_end', 'canceled_at'])

        return Response({
            'message': 'Subscription will be canceled at the end of the current billing period.',
            'subscription': SubscriptionSerializer(subscription).data,
        })


class UpgradeView(APIView):
    """Upgrade or downgrade to a different plan."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Upgrade plan',
        description='Upgrade or downgrade to a different subscription plan.',
        request=UpgradeSerializer,
        tags=['Billing'],
    )
    def post(self, request: Request) -> Response:
        serializer = UpgradeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_plan = get_object_or_404(Plan, id=serializer.validated_data['plan_id'], is_active=True)
        subscription = request.user.subscription

        if new_plan.name == 'free':
            # Downgrade to free = cancel subscription
            return CancelSubscriptionView().post(request)

        if subscription.stripe_subscription_id and new_plan.stripe_price_id_monthly:
            stripe_service = StripeService()
            price_id = (
                new_plan.stripe_price_id_monthly
                if subscription.billing_period == 'monthly'
                else new_plan.stripe_price_id_yearly
            )
            stripe_service.upgrade_subscription(subscription.stripe_subscription_id, price_id)

        subscription.plan = new_plan
        subscription.save(update_fields=['plan'])

        return Response({
            'message': f'Plan upgraded to {new_plan.display_name}.',
            'subscription': SubscriptionSerializer(subscription).data,
        })


class InvoicesListView(APIView):
    """List invoices for the current user."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='List invoices',
        description='Get paginated list of invoices.',
        responses={200: InvoiceSerializer(many=True)},
        tags=['Billing'],
    )
    def get(self, request: Request) -> Response:
        from .models import Invoice
        invoices = Invoice.objects.filter(user=request.user)
        data = InvoiceSerializer(invoices, many=True).data
        return Response(data)


class ApplyPromoView(APIView):
    """Apply a promo code to the subscription."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Apply promo code',
        description='Apply a promotional code for a discount.',
        tags=['Billing'],
    )
    def post(self, request: Request) -> Response:
        code = request.data.get('code', '').strip().upper()
        if not code:
            return Response(
                {'error': {'code': 'VALIDATION_ERROR', 'message': 'Promo code is required.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            promo = PromoCode.objects.get(code=code)
        except PromoCode.DoesNotExist:
            return Response(
                {'error': {'code': 'NOT_FOUND', 'message': 'Invalid promo code.'}},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not promo.is_valid:
            return Response(
                {'error': {'code': 'VALIDATION_ERROR', 'message': 'This promo code has expired or reached its limit.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        promo.current_uses += 1
        promo.save(update_fields=['current_uses'])

        discount_info = {}
        if promo.discount_percent > 0:
            discount_info['discount_percent'] = promo.discount_percent
        if promo.discount_amount > 0:
            discount_info['discount_amount'] = float(promo.discount_amount)

        return Response({
            'message': f'Promo code {code} applied successfully.',
            'discount': discount_info,
        })


class UsageView(APIView):
    """Get current usage statistics for the authenticated user."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get usage',
        description='Get current usage statistics (scans, words, media, API).',
        responses={200: UsageSerializer},
        tags=['Billing'],
    )
    def get(self, request: Request) -> Response:
        usage = UsageTracker.get_usage(request.user)
        return Response(usage)
