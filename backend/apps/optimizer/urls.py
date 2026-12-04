"""
Detex -- Optimizer URL Configuration.

Routes for readability, grammar, SEO, and GEO optimization endpoints.
"""

from django.urls import path

from . import views

app_name = 'optimizer'

urlpatterns = [
    path('readability/', views.ReadabilityView.as_view(), name='readability'),
    path('grammar/', views.GrammarCheckView.as_view(), name='grammar'),
    path('seo/', views.SEOAnalyzeView.as_view(), name='seo'),
    path('geo/', views.GEOAnalyzeView.as_view(), name='geo'),
]
