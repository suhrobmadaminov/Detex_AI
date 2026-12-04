"""
Detex — Billing Admin Configuration.
"""

from __future__ import annotations

from django.contrib import admin

from .models import Invoice, Payment, Plan, PromoCode, Subscription, UsageLog


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = [
        'display_name', 'name', 'price_monthly', 'price_yearly',
        'scans_per_day', 'words_per_month', 'is_active', 'sort_order',
    ]
    list_filter = ['is_active']
    list_editable = ['sort_order', 'is_active']
    ordering = ['sort_order']


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'plan', 'status', 'billing_period',
        'cancel_at_period_end', 'created_at',
    ]
    list_filter = ['status', 'billing_period', 'plan']
    search_fields = ['user__email']
    raw_id_fields = ['user', 'plan']


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'currency', 'payment_method', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['user__email']
    raw_id_fields = ['user']


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'currency', 'status', 'period_start', 'period_end', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user__email']
    raw_id_fields = ['user']


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_percent', 'discount_amount', 'current_uses', 'max_uses', 'is_active']
    list_filter = ['is_active']


@admin.register(UsageLog)
class UsageLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'action', 'amount', 'created_at']
    list_filter = ['action', 'created_at']
    search_fields = ['user__email']
    raw_id_fields = ['user']
