"""
Detex — In-App Notification Service.

Manages creation, querying, and bulk-update operations for in-app
notifications stored in the database.
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from django.conf import settings
from django.db.models import QuerySet

logger = logging.getLogger('apps')


class InAppService:
    """
    Service class for in-app notification CRUD operations.

    All methods are static / class-level so callers do not need to
    instantiate the service.
    """

    @staticmethod
    def create_notification(
        user: Any,
        notification_type: str,
        title: str,
        message: str,
        data: dict[str, Any] | None = None,
        link: str = '',
    ) -> Any:
        """
        Create and return a new in-app notification.

        Args:
            user: User model instance.
            notification_type: One of the NotificationType values.
            title: Short headline for the notification.
            message: Full notification body text.
            data: Optional JSON-serialisable payload.
            link: Optional deep-link URL.

        Returns:
            The created Notification instance.
        """
        from apps.notifications.models import Notification

        notification = Notification.objects.create(
            user=user,
            type=notification_type,
            title=title,
            message=message,
            data=data or {},
            link=link,
        )
        logger.info(
            'In-app notification created: id=%s user=%s type=%s',
            notification.id, user.id, notification_type,
        )
        return notification

    @staticmethod
    def get_unread_count(user: Any) -> int:
        """
        Return the number of unread notifications for the given user.

        Args:
            user: User model instance.

        Returns:
            Integer count of unread notifications.
        """
        from apps.notifications.models import Notification

        return Notification.objects.filter(user=user, is_read=False).count()

    @staticmethod
    def mark_read(user: Any, notification_ids: list[UUID]) -> int:
        """
        Mark specific notifications as read for the given user.

        Only updates notifications that belong to the user and are
        currently unread, preventing unauthorised cross-user updates.

        Args:
            user: User model instance.
            notification_ids: List of notification UUIDs to mark as read.

        Returns:
            Number of notifications actually updated.
        """
        from apps.notifications.models import Notification

        updated = Notification.objects.filter(
            user=user,
            id__in=notification_ids,
            is_read=False,
        ).update(is_read=True)

        logger.info(
            'Marked %d notification(s) as read for user %s.',
            updated, user.id,
        )
        return updated

    @staticmethod
    def mark_all_read(user: Any) -> int:
        """
        Mark all unread notifications as read for the given user.

        Args:
            user: User model instance.

        Returns:
            Number of notifications actually updated.
        """
        from apps.notifications.models import Notification

        updated = Notification.objects.filter(
            user=user,
            is_read=False,
        ).update(is_read=True)

        logger.info(
            'Marked all (%d) notifications as read for user %s.',
            updated, user.id,
        )
        return updated

    @staticmethod
    def get_notifications(
        user: Any,
        is_read: bool | None = None,
        limit: int = 50,
    ) -> QuerySet:
        """
        Retrieve notifications for a user with optional read-status filtering.

        Args:
            user: User model instance.
            is_read: If provided, filter by read status.
            limit: Maximum number of notifications to return.

        Returns:
            QuerySet of Notification objects ordered by creation date desc.
        """
        from apps.notifications.models import Notification

        qs = Notification.objects.filter(user=user)
        if is_read is not None:
            qs = qs.filter(is_read=is_read)
        return qs[:limit]
