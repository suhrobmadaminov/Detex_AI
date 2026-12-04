"""
Detex -- API Keys URL Configuration.

Routes for API key management endpoints.
"""

from django.urls import path

from . import views

app_name = 'api_keys'

urlpatterns = [
    path('', views.APIKeyListCreateView.as_view(), name='list-create'),
    path('<uuid:id>/', views.APIKeyDetailView.as_view(), name='detail'),
    path('<uuid:id>/revoke/', views.APIKeyRevokeView.as_view(), name='revoke'),
    path('<uuid:id>/usage/', views.APIKeyUsageView.as_view(), name='usage'),
]
