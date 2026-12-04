"""
Detex -- Reports URL Configuration.

Routes for report generation, download, sharing, verification, and certificates.
"""

from django.urls import path

from . import views

app_name = 'reports'

urlpatterns = [
    path(
        'generate/<uuid:scan_id>/',
        views.GenerateReportView.as_view(),
        name='generate',
    ),
    path(
        '<uuid:id>/download/',
        views.DownloadReportView.as_view(),
        name='download',
    ),
    path(
        '<uuid:id>/share/',
        views.ShareReportView.as_view(),
        name='share',
    ),
    path(
        'verify/<str:hash>/',
        views.VerifyCertificateView.as_view(),
        name='verify',
    ),
    path(
        'certificate/',
        views.CreateCertificateView.as_view(),
        name='certificate',
    ),
]
