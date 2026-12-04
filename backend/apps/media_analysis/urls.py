"""
Detex — Media Analysis URL Configuration.

All media analysis endpoints under /api/v1/media/.
"""

from django.urls import path

from . import views

app_name = 'media_analysis'

urlpatterns = [
    # Upload and analyze
    path('video/', views.VideoAnalyzeView.as_view(), name='analyze-video'),
    path('audio/', views.AudioAnalyzeView.as_view(), name='analyze-audio'),
    path('image/', views.ImageAnalyzeView.as_view(), name='analyze-image'),

    # Listing and detail
    path('scans/', views.MediaScanListView.as_view(), name='scan-list'),
    path('scans/<uuid:id>/', views.MediaScanDetailView.as_view(), name='scan-detail'),
]
