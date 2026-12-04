"""
Detex — Analytics URL Configuration.

All analytics endpoints under /api/v1/analytics/.
"""

from django.urls import path

from . import views

app_name = 'analytics'

urlpatterns = [
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('users/', views.UserAnalyticsView.as_view(), name='users'),
    path('revenue/', views.RevenueAnalyticsView.as_view(), name='revenue'),
    path('detection/', views.DetectionAnalyticsView.as_view(), name='detection'),
    path('export/', views.ExportView.as_view(), name='export'),
]
