"""
Detex — Detection URL Configuration.

All AI detection endpoints under /api/v1/detection/.
"""

from django.urls import path

from . import views

app_name = 'detection'

urlpatterns = [
    # Scan creation
    path('text/', views.ScanTextView.as_view(), name='scan-text'),
    path('file/', views.ScanFileView.as_view(), name='scan-file'),
    path('url/', views.ScanURLView.as_view(), name='scan-url'),

    # Scan listing and detail
    path('scans/', views.ScanListView.as_view(), name='scan-list'),
    path('scans/<uuid:id>/', views.ScanDetailView.as_view(), name='scan-detail'),
    path('scans/<uuid:id>/result/', views.ScanResultView.as_view(), name='scan-result'),
]
