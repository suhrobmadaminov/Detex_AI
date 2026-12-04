"""
Detex — Plagiarism URL Configuration.

All plagiarism and fact-check endpoints under /api/v1/plagiarism/.
"""

from django.urls import path

from . import views

app_name = 'plagiarism'

urlpatterns = [
    # Plagiarism checking
    path('check/', views.PlagiarismCheckView.as_view(), name='plagiarism-check'),
    path('results/<uuid:id>/', views.PlagiarismResultView.as_view(), name='plagiarism-result'),

    # Fact checking
    path('factcheck/check/', views.FactCheckView.as_view(), name='factcheck-check'),
    path('factcheck/results/<uuid:id>/', views.FactCheckResultView.as_view(), name='factcheck-result'),
]
