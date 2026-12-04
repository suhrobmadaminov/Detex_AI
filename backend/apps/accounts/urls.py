"""
Detex — Accounts URL Configuration.

All authentication and user management endpoints under /api/v1/auth/.
"""

from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    # Registration & Login
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('token/refresh/', views.TokenRefreshView.as_view(), name='token-refresh'),

    # User Profile
    path('me/', views.MeView.as_view(), name='me'),
    path('me/password/', views.ChangePasswordView.as_view(), name='change-password'),

    # Email Verification
    path('verify-email/', views.VerifyEmailView.as_view(), name='verify-email'),

    # Password Reset
    path('forgot-password/', views.ForgotPasswordView.as_view(), name='forgot-password'),
    path('reset-password/', views.ResetPasswordView.as_view(), name='reset-password'),

    # OAuth
    path('google/', views.GoogleCallbackView.as_view(), name='google-auth'),
    path('telegram/', views.TelegramCallbackView.as_view(), name='telegram-auth'),

    # Style Fingerprint
    path('style/upload/', views.StyleFingerprintUploadView.as_view(), name='style-upload'),
    path('style/', views.StyleFingerprintDetailView.as_view(), name='style-detail'),
]
