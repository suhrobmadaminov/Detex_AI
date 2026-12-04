"""
Detex — Notification URL Configuration.

All notification endpoints under /api/v1/notifications/.
"""

from django.urls import path

from . import views

app_name = 'notifications'

urlpatterns = [
    path('', views.NotificationListView.as_view(), name='list'),
    path('read/', views.MarkReadView.as_view(), name='mark-read'),
    path('read-all/', views.MarkAllReadView.as_view(), name='mark-all-read'),
    path('unread-count/', views.UnreadCountView.as_view(), name='unread-count'),
    path('preferences/', views.PreferencesView.as_view(), name='preferences'),
]
