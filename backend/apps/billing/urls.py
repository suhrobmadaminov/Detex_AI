"""
Detex — Billing URL Configuration.

All billing endpoints under /api/v1/billing/.
"""

from django.urls import path

from . import views, webhooks

app_name = 'billing'

urlpatterns = [
    path('plans/', views.PlansListView.as_view(), name='plans-list'),
    path('subscribe/', views.SubscribeView.as_view(), name='subscribe'),
    path('cancel/', views.CancelSubscriptionView.as_view(), name='cancel'),
    path('upgrade/', views.UpgradeView.as_view(), name='upgrade'),
    path('invoices/', views.InvoicesListView.as_view(), name='invoices'),
    path('promo/', views.ApplyPromoView.as_view(), name='promo'),
    path('usage/', views.UsageView.as_view(), name='usage'),

    # Webhooks
    path('webhook/stripe/', webhooks.stripe_webhook_view, name='webhook-stripe'),
    path('webhook/payme/', webhooks.payme_webhook_view, name='webhook-payme'),
    path('webhook/click/', webhooks.click_webhook_view, name='webhook-click'),
]
