"""
Detex — Billing Models.

Models for subscription plans, user subscriptions, payments,
invoices, promo codes, and usage tracking.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from core.constants import BILLING_PERIOD_CHOICES, PLAN_NAMES, SUBSCRIPTION_STATUS_CHOICES
from core.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Plan(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Subscription plan definition with feature flags and limits.

    5 plans: Free, Pro, Team, Education, Enterprise.
    """

    name = models.CharField(
        max_length=20,
        choices=PLAN_NAMES,
        unique=True,
        db_index=True,
    )
    display_name = models.CharField(max_length=50)
    description = models.TextField(blank=True, default='')

    # Pricing
    price_monthly = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    price_yearly = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    stripe_price_id_monthly = models.CharField(max_length=100, blank=True, default='')
    stripe_price_id_yearly = models.CharField(max_length=100, blank=True, default='')

    # Limits (-1 = unlimited)
    scans_per_day = models.IntegerField(default=5, help_text='-1 for unlimited')
    words_per_month = models.IntegerField(default=10000, help_text='-1 for unlimited')
    humanize_words_per_month = models.IntegerField(default=0)
    media_files_per_month = models.IntegerField(default=0)
    plagiarism_checks_per_month = models.IntegerField(default=0)
    fact_checks_per_month = models.IntegerField(default=0)
    api_requests_per_day = models.IntegerField(default=0)
    api_keys_limit = models.IntegerField(default=0)
    team_seats = models.IntegerField(default=1)

    # Feature flags
    has_humanizer = models.BooleanField(default=False)
    has_media_analysis = models.BooleanField(default=False)
    has_plagiarism = models.BooleanField(default=False)
    has_fact_check = models.BooleanField(default=False)
    has_api_access = models.BooleanField(default=False)
    has_word_highlight = models.BooleanField(default=False)
    has_layer_breakdown = models.BooleanField(default=False)
    has_style_fingerprint = models.BooleanField(default=False)
    has_pdf_reports = models.BooleanField(default=False)
    has_certificate = models.BooleanField(default=False)
    has_chrome_extension = models.BooleanField(default=False)
    has_seo_optimizer = models.BooleanField(default=False)
    has_geo_optimizer = models.BooleanField(default=False)

    # Data retention
    data_retention_days = models.IntegerField(default=7, help_text='Days to keep scan history')

    # Ordering
    sort_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'billing_plan'
        ordering = ['sort_order']
        verbose_name = 'Plan'
        verbose_name_plural = 'Plans'

    def __str__(self) -> str:
        return self.display_name


class Subscription(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    User subscription linking a user to a plan.

    Each user has exactly one subscription (defaulting to Free).
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subscription',
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.PROTECT,
        related_name='subscriptions',
    )
    status = models.CharField(
        max_length=15,
        choices=SUBSCRIPTION_STATUS_CHOICES,
        default='active',
        db_index=True,
    )
    billing_period = models.CharField(
        max_length=10,
        choices=BILLING_PERIOD_CHOICES,
        default='monthly',
    )

    # Stripe
    stripe_customer_id = models.CharField(max_length=100, blank=True, default='')
    stripe_subscription_id = models.CharField(max_length=100, blank=True, default='')

    # Dates
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    canceled_at = models.DateTimeField(null=True, blank=True)
    cancel_at_period_end = models.BooleanField(default=False)

    class Meta:
        db_table = 'billing_subscription'
        verbose_name = 'Subscription'
        verbose_name_plural = 'Subscriptions'
        indexes = [
            models.Index(fields=['user'], condition=models.Q(status='active'),
                         name='idx_subscription_user_active'),
        ]

    def __str__(self) -> str:
        return f'{self.user} → {self.plan} ({self.status})'


class Payment(UUIDPrimaryKeyMixin, TimestampMixin):
    """Record of a payment transaction."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='payments',
    )
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    payment_method = models.CharField(
        max_length=20,
        choices=[('stripe', 'Stripe'), ('payme', 'Payme'), ('click', 'Click')],
        default='stripe',
    )
    status = models.CharField(
        max_length=15,
        choices=[('pending', 'Pending'), ('completed', 'Completed'),
                 ('failed', 'Failed'), ('refunded', 'Refunded')],
        default='pending',
    )
    stripe_payment_intent_id = models.CharField(max_length=100, blank=True, default='')
    stripe_invoice_id = models.CharField(max_length=100, blank=True, default='')
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'billing_payment'
        ordering = ['-created_at']
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'

    def __str__(self) -> str:
        return f'Payment {self.id}: ${self.amount} ({self.status})'


class Invoice(UUIDPrimaryKeyMixin, TimestampMixin):
    """Invoice for a billing period."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='invoices',
    )
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    status = models.CharField(
        max_length=15,
        choices=[('draft', 'Draft'), ('open', 'Open'), ('paid', 'Paid'),
                 ('void', 'Void'), ('uncollectible', 'Uncollectible')],
        default='draft',
    )
    stripe_invoice_id = models.CharField(max_length=100, blank=True, default='')
    period_start = models.DateTimeField(null=True, blank=True)
    period_end = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    pdf_url = models.URLField(blank=True, default='')

    class Meta:
        db_table = 'billing_invoice'
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'Invoice {self.id}: ${self.amount} ({self.status})'


class PromoCode(UUIDPrimaryKeyMixin, TimestampMixin):
    """Promotional code for discounts."""

    code = models.CharField(max_length=50, unique=True, db_index=True)
    discount_percent = models.IntegerField(
        default=0,
        help_text='Discount percentage (0-100).',
    )
    discount_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text='Fixed discount amount in USD.',
    )
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    max_uses = models.IntegerField(default=0, help_text='0 = unlimited')
    current_uses = models.IntegerField(default=0)
    applicable_plans = models.ManyToManyField(Plan, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'billing_promo_code'

    def __str__(self) -> str:
        return f'Promo: {self.code}'

    @property
    def is_valid(self) -> bool:
        from django.utils import timezone
        now = timezone.now()
        return (
            self.is_active
            and self.valid_from <= now <= self.valid_until
            and (self.max_uses == 0 or self.current_uses < self.max_uses)
        )


class UsageLog(UUIDPrimaryKeyMixin):
    """Detailed log of individual usage events."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='usage_logs',
    )
    action = models.CharField(
        max_length=30,
        choices=[
            ('scan', 'Scan'), ('humanize', 'Humanize'),
            ('media', 'Media Analysis'), ('plagiarism', 'Plagiarism Check'),
            ('fact_check', 'Fact Check'), ('api_request', 'API Request'),
        ],
        db_index=True,
    )
    amount = models.IntegerField(default=1, help_text='Words processed or files analyzed.')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'billing_usage_log'
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.user}: {self.action} ({self.amount})'
