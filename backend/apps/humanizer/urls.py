"""Detex — Humanizer URL Configuration."""

from django.urls import path
from . import views

app_name = 'humanizer'

urlpatterns = [
    path('text/', views.HumanizeTextView.as_view(), name='humanize-text'),
    path('requests/', views.HumanizeHistoryView.as_view(), name='humanize-history'),
    path('requests/<uuid:id>/', views.HumanizeResultView.as_view(), name='humanize-result'),
]
