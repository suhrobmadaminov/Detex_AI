"""
Detex — Accounts Serializers.

Serializers for registration, login, JWT token pairs,
user profiles, password management, OAuth, and style fingerprints.
"""

from __future__ import annotations

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import (
    EmailVerificationToken,
    PasswordResetToken,
    Profile,
    StyleFingerprint,
    User,
)


class DetexTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Custom JWT token serializer that includes user info in token claims."""

    @classmethod
    def get_token(cls, user: User):
        token = super().get_token(user)
        token['email'] = user.email
        token['full_name'] = user.full_name
        token['is_superadmin'] = user.is_superadmin
        return token


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer for new user registration."""

    password = serializers.CharField(
        write_only=True,
        min_length=8,
        validators=[validate_password],
        help_text='Minimum 8 characters, must include mixed case and numbers.',
    )
    password_confirm = serializers.CharField(
        write_only=True,
        help_text='Must match the password field.',
    )

    class Meta:
        model = User
        fields = ['email', 'full_name', 'password', 'password_confirm', 'language']
        extra_kwargs = {
            'email': {'required': True},
            'full_name': {'required': False},
            'language': {'required': False},
        }

    def validate_email(self, value: str) -> str:
        email = value.lower().strip()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return email

    def validate(self, attrs: dict) -> dict:
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        return attrs

    def create(self, validated_data: dict) -> User:
        password = validated_data.pop('password')
        user = User.objects.create_user(
            password=password,
            **validated_data,
        )
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for email+password login."""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs: dict) -> dict:
        email = attrs['email'].lower().strip()
        password = attrs['password']

        user = authenticate(email=email, password=password)

        if user is None:
            raise serializers.ValidationError('Invalid email or password.')

        if not user.is_active:
            raise serializers.ValidationError('This account has been deactivated.')

        if user.is_blocked:
            raise serializers.ValidationError('This account has been blocked. Contact support.')

        attrs['user'] = user
        return attrs


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user profile data (read)."""

    plan_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'full_name', 'avatar',
            'language', 'timezone', 'is_email_verified',
            'total_scans', 'total_humanizations',
            'last_scan_at', 'last_login_at', 'login_count',
            'plan_name', 'created_at',
        ]
        read_only_fields = [
            'id', 'email', 'is_email_verified',
            'total_scans', 'total_humanizations',
            'last_scan_at', 'last_login_at', 'login_count',
            'plan_name', 'created_at',
        ]

    def get_plan_name(self, obj: User) -> str:
        subscription = getattr(obj, 'subscription', None)
        if subscription and subscription.status == 'active':
            return subscription.plan.display_name
        return 'Free'


class ProfileSerializer(serializers.ModelSerializer):
    """Serializer for extended user profile data."""

    class Meta:
        model = Profile
        fields = ['bio', 'organization', 'role', 'website', 'country']


class UserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user profile."""

    profile = ProfileSerializer(required=False)

    class Meta:
        model = User
        fields = ['full_name', 'username', 'avatar', 'language', 'timezone', 'profile']

    def validate_username(self, value: str) -> str:
        if value:
            value = value.strip()
            if len(value) < 3:
                raise serializers.ValidationError('Username must be at least 3 characters.')
            if not value.isalnum() and '_' not in value:
                raise serializers.ValidationError('Username can only contain letters, numbers, and underscores.')
            if User.objects.filter(username=value).exclude(pk=self.instance.pk).exists():
                raise serializers.ValidationError('This username is already taken.')
        return value

    def update(self, instance: User, validated_data: dict) -> User:
        profile_data = validated_data.pop('profile', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if profile_data:
            profile, _ = Profile.objects.get_or_create(user=instance)
            for attr, value in profile_data.items():
                setattr(profile, attr, value)
            profile.save()

        return instance


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for changing password while logged in."""

    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        min_length=8,
        validators=[validate_password],
    )
    new_password_confirm = serializers.CharField(required=True, write_only=True)

    def validate_old_password(self, value: str) -> str:
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value

    def validate(self, attrs: dict) -> dict:
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': 'New passwords do not match.'})
        return attrs


class GoogleAuthSerializer(serializers.Serializer):
    """Serializer for Google OAuth callback."""

    credential = serializers.CharField(
        required=True,
        help_text='Google ID token or authorization code.',
    )


class TelegramAuthSerializer(serializers.Serializer):
    """Serializer for Telegram Login Widget authentication."""

    id = serializers.IntegerField(required=True)
    first_name = serializers.CharField(required=False, default='')
    last_name = serializers.CharField(required=False, default='')
    username = serializers.CharField(required=False, default='')
    photo_url = serializers.URLField(required=False, default='')
    auth_date = serializers.IntegerField(required=True)
    hash = serializers.CharField(required=True)


class ForgotPasswordSerializer(serializers.Serializer):
    """Serializer for requesting a password reset email."""

    email = serializers.EmailField(required=True)


class ResetPasswordSerializer(serializers.Serializer):
    """Serializer for resetting password with a token."""

    token = serializers.CharField(required=True)
    new_password = serializers.CharField(
        required=True,
        write_only=True,
        min_length=8,
        validators=[validate_password],
    )
    new_password_confirm = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs: dict) -> dict:
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': 'Passwords do not match.'})

        try:
            reset_token = PasswordResetToken.objects.get(
                token=attrs['token'],
                is_used=False,
            )
        except PasswordResetToken.DoesNotExist:
            raise serializers.ValidationError({'token': 'Invalid or expired reset token.'})

        if reset_token.is_expired:
            raise serializers.ValidationError({'token': 'This reset token has expired.'})

        attrs['reset_token'] = reset_token
        return attrs


class VerifyEmailSerializer(serializers.Serializer):
    """Serializer for email verification."""

    token = serializers.CharField(required=True)


class StyleFingerprintSerializer(serializers.ModelSerializer):
    """Serializer for viewing Style Fingerprint data."""

    class Meta:
        model = StyleFingerprint
        fields = [
            'id', 'avg_sentence_length', 'sentence_length_std',
            'vocabulary_richness', 'avg_word_length',
            'favorite_transitions', 'formality_level',
            'passive_voice_ratio', 'is_active',
            'created_at', 'updated_at',
        ]
        read_only_fields = fields


class StyleFingerprintUploadSerializer(serializers.Serializer):
    """Serializer for uploading text samples for Style Fingerprint analysis."""

    texts = serializers.ListField(
        child=serializers.CharField(min_length=100, max_length=50000),
        min_length=1,
        max_length=10,
        help_text='List of 1-10 text samples (each at least 100 characters).',
    )
