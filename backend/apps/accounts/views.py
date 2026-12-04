"""
Detex — Accounts Views.

API endpoints for registration, login, logout, token refresh,
user profile, password management, OAuth, email verification,
and style fingerprint management.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView as BaseTokenRefreshView

from core.exceptions import DetexAPIException
from core.utils import generate_random_string

from .models import EmailVerificationToken, PasswordResetToken, User
from .serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    GoogleAuthSerializer,
    LoginSerializer,
    ProfileSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    StyleFingerprintSerializer,
    StyleFingerprintUploadSerializer,
    TelegramAuthSerializer,
    UserSerializer,
    UserUpdateSerializer,
    VerifyEmailSerializer,
)
from .tasks import send_password_reset_email, send_verification_email, send_welcome_email

logger = logging.getLogger('apps')


class RegisterView(generics.CreateAPIView):
    """Register a new user account."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        summary='Register new user',
        description='Create a new user account. A verification email will be sent.',
        responses={201: UserSerializer},
        tags=['Authentication'],
    )
    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Create verification token and send email
        token = generate_random_string(64)
        EmailVerificationToken.objects.create(
            user=user,
            token=token,
            expires_at=timezone.now() + timedelta(hours=24),
        )
        send_verification_email.delay(user.id, token)
        send_welcome_email.delay(user.id)

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)

        logger.info('New user registered: %s', user.email)

        return Response(
            {
                'user': UserSerializer(user).data,
                'tokens': {
                    'access': str(refresh.access_token),
                    'refresh': str(refresh),
                },
                'message': 'Registration successful. Please verify your email.',
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate with email and password to receive JWT tokens."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary='Login',
        description='Authenticate with email and password. Returns JWT access and refresh tokens.',
        request=LoginSerializer,
        responses={200: UserSerializer},
        tags=['Authentication'],
    )
    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data['user']

        # Update login tracking
        user.last_login_at = timezone.now()
        user.login_count += 1
        user.save(update_fields=['last_login_at', 'login_count'])

        refresh = RefreshToken.for_user(user)

        logger.info('User logged in: %s', user.email)

        return Response({
            'user': UserSerializer(user).data,
            'tokens': {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
        })


class LogoutView(APIView):
    """Logout by blacklisting the refresh token."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Logout',
        description='Blacklist the refresh token to invalidate the session.',
        tags=['Authentication'],
    )
    def post(self, request: Request) -> Response:
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {'error': {'code': 'VALIDATION_ERROR', 'message': 'Refresh token is required.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            pass  # Token may already be blacklisted or invalid

        return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)


class TokenRefreshView(BaseTokenRefreshView):
    """Refresh an expired access token using a valid refresh token."""

    @extend_schema(
        summary='Refresh token',
        description='Get a new access token using a valid refresh token.',
        tags=['Authentication'],
    )
    def post(self, request: Request, *args, **kwargs) -> Response:
        return super().post(request, *args, **kwargs)


class MeView(APIView):
    """Get or update the current authenticated user's profile."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get current user',
        description='Return the authenticated user profile with plan information.',
        responses={200: UserSerializer},
        tags=['User'],
    )
    def get(self, request: Request) -> Response:
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    @extend_schema(
        summary='Update profile',
        description='Update the current user profile fields.',
        request=UserUpdateSerializer,
        responses={200: UserSerializer},
        tags=['User'],
    )
    def patch(self, request: Request) -> Response:
        serializer = UserUpdateSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    """Change the current user's password."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Change password',
        description='Change password for the authenticated user.',
        request=ChangePasswordSerializer,
        tags=['User'],
    )
    def put(self, request: Request) -> Response:
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)

        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])

        logger.info('Password changed for user: %s', request.user.email)

        return Response({'message': 'Password changed successfully.'})


class VerifyEmailView(APIView):
    """Verify user's email address using a token."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary='Verify email',
        description='Verify the user email address with the token sent via email.',
        request=VerifyEmailSerializer,
        tags=['Authentication'],
    )
    def post(self, request: Request) -> Response:
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            verification = EmailVerificationToken.objects.get(
                token=serializer.validated_data['token'],
                is_used=False,
            )
        except EmailVerificationToken.DoesNotExist:
            raise DetexAPIException(
                code='INVALID_TOKEN',
                message='Invalid or expired verification token.',
            )

        if verification.is_expired:
            raise DetexAPIException(
                code='TOKEN_EXPIRED',
                message='This verification token has expired. Request a new one.',
            )

        verification.user.is_email_verified = True
        verification.user.save(update_fields=['is_email_verified'])
        verification.is_used = True
        verification.save(update_fields=['is_used'])

        logger.info('Email verified for user: %s', verification.user.email)

        return Response({'message': 'Email verified successfully.'})


class ForgotPasswordView(APIView):
    """Request a password reset email."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary='Forgot password',
        description='Send a password reset link to the specified email.',
        request=ForgotPasswordSerializer,
        tags=['Authentication'],
    )
    def post(self, request: Request) -> Response:
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email'].lower().strip()
        try:
            user = User.objects.get(email=email)
            token = generate_random_string(64)
            PasswordResetToken.objects.create(
                user=user,
                token=token,
                expires_at=timezone.now() + timedelta(hours=1),
            )
            send_password_reset_email.delay(user.id, token)
        except User.DoesNotExist:
            pass  # Don't reveal whether the email exists

        return Response({
            'message': 'If an account with that email exists, a reset link has been sent.',
        })


class ResetPasswordView(APIView):
    """Reset password using a token from the reset email."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary='Reset password',
        description='Reset the user password using the token from the reset email.',
        request=ResetPasswordSerializer,
        tags=['Authentication'],
    )
    def post(self, request: Request) -> Response:
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        reset_token = serializer.validated_data['reset_token']
        user = reset_token.user

        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])

        reset_token.is_used = True
        reset_token.save(update_fields=['is_used'])

        logger.info('Password reset for user: %s', user.email)

        return Response({'message': 'Password reset successfully. You can now log in.'})


class GoogleCallbackView(APIView):
    """Handle Google OAuth callback and return JWT tokens."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary='Google OAuth',
        description='Authenticate or register via Google OAuth.',
        request=GoogleAuthSerializer,
        tags=['Authentication'],
    )
    def post(self, request: Request) -> Response:
        serializer = GoogleAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        credential = serializer.validated_data['credential']

        try:
            from google.oauth2 import id_token
            from google.auth.transport import requests as google_requests

            idinfo = id_token.verify_oauth2_token(
                credential,
                google_requests.Request(),
                settings.GOOGLE_CLIENT_ID,
            )
        except Exception:
            raise DetexAPIException(
                code='AUTHENTICATION_REQUIRED',
                message='Invalid Google credential.',
            )

        google_id = idinfo['sub']
        email = idinfo.get('email', '').lower()
        full_name = idinfo.get('name', '')

        # Find existing user by Google ID or email
        user = User.objects.filter(google_id=google_id).first()
        if not user:
            user = User.objects.filter(email=email).first()
            if user:
                user.google_id = google_id
                user.save(update_fields=['google_id'])
            else:
                user = User.objects.create_user(
                    email=email,
                    full_name=full_name,
                    google_id=google_id,
                    is_email_verified=True,
                )

        user.last_login_at = timezone.now()
        user.login_count += 1
        user.save(update_fields=['last_login_at', 'login_count'])

        refresh = RefreshToken.for_user(user)

        return Response({
            'user': UserSerializer(user).data,
            'tokens': {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
        })


class TelegramCallbackView(APIView):
    """Handle Telegram Login Widget callback and return JWT tokens."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary='Telegram login',
        description='Authenticate or register via Telegram Login Widget.',
        request=TelegramAuthSerializer,
        tags=['Authentication'],
    )
    def post(self, request: Request) -> Response:
        serializer = TelegramAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        # Verify Telegram auth data
        if not self._verify_telegram_auth(data):
            raise DetexAPIException(
                code='AUTHENTICATION_REQUIRED',
                message='Invalid Telegram authentication data.',
            )

        telegram_id = data['id']
        first_name = data.get('first_name', '')
        last_name = data.get('last_name', '')
        full_name = f'{first_name} {last_name}'.strip()

        # Find or create user
        user = User.objects.filter(telegram_id=telegram_id).first()
        if not user:
            email = f'tg_{telegram_id}@telegram.detex.ai'
            user = User.objects.create_user(
                email=email,
                full_name=full_name,
                telegram_id=telegram_id,
                is_email_verified=False,
            )

        user.last_login_at = timezone.now()
        user.login_count += 1
        user.save(update_fields=['last_login_at', 'login_count'])

        refresh = RefreshToken.for_user(user)

        return Response({
            'user': UserSerializer(user).data,
            'tokens': {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
        })

    @staticmethod
    def _verify_telegram_auth(data: dict) -> bool:
        """Verify Telegram Login Widget data using HMAC-SHA-256."""
        bot_token = settings.TELEGRAM_BOT_TOKEN
        if not bot_token:
            return False

        auth_date = data.get('auth_date', 0)
        if time.time() - auth_date > 86400:
            return False

        received_hash = data.pop('hash', '')
        check_items = sorted(
            [f'{k}={v}' for k, v in data.items() if v],
        )
        check_string = '\n'.join(check_items)

        secret_key = hashlib.sha256(bot_token.encode()).digest()
        computed_hash = hmac.new(
            secret_key,
            check_string.encode(),
            hashlib.sha256,
        ).hexdigest()

        data['hash'] = received_hash
        return hmac.compare_digest(computed_hash, received_hash)


class StyleFingerprintUploadView(APIView):
    """Upload text samples to create or update a Style Fingerprint."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Upload style samples',
        description='Upload 1-10 text samples to analyze and create a writing style fingerprint.',
        request=StyleFingerprintUploadSerializer,
        responses={201: StyleFingerprintSerializer},
        tags=['Style Fingerprint'],
    )
    def post(self, request: Request) -> Response:
        serializer = StyleFingerprintUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        texts = serializer.validated_data['texts']

        from apps.humanizer.services.style_fingerprint import StyleFingerprintService
        fingerprint_data = StyleFingerprintService.analyze_style(texts)

        from .models import StyleFingerprint
        fingerprint, created = StyleFingerprint.objects.update_or_create(
            user=request.user,
            defaults={
                'sample_texts': texts,
                **fingerprint_data,
                'is_active': True,
            },
        )

        status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(
            StyleFingerprintSerializer(fingerprint).data,
            status=status_code,
        )


class StyleFingerprintDetailView(APIView):
    """Get or delete the current user's Style Fingerprint."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Get style fingerprint',
        description='Retrieve the current user\'s style fingerprint.',
        responses={200: StyleFingerprintSerializer},
        tags=['Style Fingerprint'],
    )
    def get(self, request: Request) -> Response:
        from .models import StyleFingerprint
        try:
            fingerprint = StyleFingerprint.objects.get(user=request.user)
        except StyleFingerprint.DoesNotExist:
            return Response(
                {'message': 'No style fingerprint found. Upload text samples to create one.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(StyleFingerprintSerializer(fingerprint).data)

    @extend_schema(
        summary='Delete style fingerprint',
        description='Delete the current user\'s style fingerprint.',
        tags=['Style Fingerprint'],
    )
    def delete(self, request: Request) -> Response:
        from .models import StyleFingerprint
        deleted, _ = StyleFingerprint.objects.filter(user=request.user).delete()
        if not deleted:
            return Response(
                {'message': 'No style fingerprint found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)
