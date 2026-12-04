"""
Detex — Billing Serializers.

Serializers for plans, subscriptions, payments, invoices, promo codes, and usage.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import Invoice, Payment, Plan, PromoCode, Subscription


class PlanSerializer(serializers.ModelSerializer):
    """Serializer for subscription plan display."""

    class Meta:
        model = Plan
        fields = [
            'id', 'name', 'display_name', 'description',
            'price_monthly', 'price_yearly',
            'scans_per_day', 'words_per_month',
            'humanize_words_per_month', 'media_files_per_month',
            'plagiarism_checks_per_month', 'fact_checks_per_month',
            'api_requests_per_day', 'api_keys_limit', 'team_seats',
            'has_humanizer', 'has_media_analysis', 'has_plagiarism',
            'has_fact_check', 'has_api_access', 'has_word_highlight',
            'has_layer_breakdown', 'has_style_fingerprint',
            'has_pdf_reports', 'has_certificate', 'has_chrome_extension',
            'has_seo_optimizer', 'has_geo_optimizer',
            'data_retention_days',
        ]
        read_only_fields = fields


class SubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for user subscription data."""

    plan = PlanSerializer(read_only=True)

    class Meta:
        model = Subscription
        fields = [
            'id', 'plan', 'status', 'billing_period',
            'current_period_start', 'current_period_end',
            'cancel_at_period_end', 'created_at',
        ]
        read_only_fields = fields


class SubscribeSerializer(serializers.Serializer):
    """Serializer for subscribing to a plan."""

    plan_id = serializers.UUIDField(required=True)
    billing_period = serializers.ChoiceField(
        choices=['monthly', 'yearly'],
        default='monthly',
    )


class UpgradeSerializer(serializers.Serializer):
    """Serializer for upgrading/downgrading a plan."""

    plan_id = serializers.UUIDField(required=True)


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for payment records."""

    class Meta:
        model = Payment
        fields = [
            'id', 'amount', 'currency', 'payment_method',
            'status', 'created_at',
        ]
        read_only_fields = fields


class InvoiceSerializer(serializers.ModelSerializer):
    """Serializer for invoice records."""

    class Meta:
        model = Invoice
        fields = [
            'id', 'amount', 'currency', 'status',
            'period_start', 'period_end', 'paid_at',
            'pdf_url', 'created_at',
        ]
        read_only_fields = fields


class PromoCodeSerializer(serializers.Serializer):
    """Serializer for applying a promo code."""

    code = serializers.CharField(max_length=50, required=True)


class UsageSerializer(serializers.Serializer):
    """Serializer for usage data display."""

    scans_today = serializers.IntegerField()
    scans_limit_daily = serializers.IntegerField()
    words_this_month = serializers.IntegerField()
    words_limit_monthly = serializers.IntegerField()
    humanize_words_this_month = serializers.IntegerField()
    humanize_limit_monthly = serializers.IntegerField()
    media_this_month = serializers.IntegerField()
    media_limit_monthly = serializers.IntegerField()
    api_requests_today = serializers.IntegerField()
    api_limit_daily = serializers.IntegerField()
    plan_name = serializers.CharField()
