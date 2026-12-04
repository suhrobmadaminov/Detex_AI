"""
Detex — Custom Exception Handler and Error Codes.

Provides a unified error response format for the entire API.
"""

from __future__ import annotations

import logging
from typing import Any

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger('apps')

ERROR_CODES: dict[str, int] = {
    'VALIDATION_ERROR': status.HTTP_400_BAD_REQUEST,
    'AUTHENTICATION_REQUIRED': status.HTTP_401_UNAUTHORIZED,
    'PERMISSION_DENIED': status.HTTP_403_FORBIDDEN,
    'NOT_FOUND': status.HTTP_404_NOT_FOUND,
    'SCAN_LIMIT_EXCEEDED': status.HTTP_429_TOO_MANY_REQUESTS,
    'WORD_LIMIT_EXCEEDED': status.HTTP_429_TOO_MANY_REQUESTS,
    'HUMANIZER_LIMIT_EXCEEDED': status.HTTP_429_TOO_MANY_REQUESTS,
    'MEDIA_LIMIT_EXCEEDED': status.HTTP_429_TOO_MANY_REQUESTS,
    'API_RATE_LIMIT': status.HTTP_429_TOO_MANY_REQUESTS,
    'TEXT_TOO_SHORT': status.HTTP_422_UNPROCESSABLE_ENTITY,
    'TEXT_TOO_LONG': status.HTTP_422_UNPROCESSABLE_ENTITY,
    'UNSUPPORTED_FILE_TYPE': status.HTTP_422_UNPROCESSABLE_ENTITY,
    'FILE_TOO_LARGE': status.HTTP_422_UNPROCESSABLE_ENTITY,
    'PROCESSING_FAILED': status.HTTP_500_INTERNAL_SERVER_ERROR,
    'ML_SERVICE_UNAVAILABLE': status.HTTP_503_SERVICE_UNAVAILABLE,
    'PAYMENT_FAILED': status.HTTP_402_PAYMENT_REQUIRED,
    'SUBSCRIPTION_EXPIRED': status.HTTP_402_PAYMENT_REQUIRED,
    'ACCOUNT_BLOCKED': status.HTTP_403_FORBIDDEN,
    'EMAIL_NOT_VERIFIED': status.HTTP_403_FORBIDDEN,
    'INVALID_TOKEN': status.HTTP_401_UNAUTHORIZED,
    'TOKEN_EXPIRED': status.HTTP_401_UNAUTHORIZED,
}


class DetexAPIException(APIException):
    """Custom exception class providing structured error responses with error codes."""

    def __init__(
        self,
        code: str = 'PROCESSING_FAILED',
        message: str = 'An error occurred.',
        details: dict[str, Any] | None = None,
    ) -> None:
        self.error_code = code
        self.error_details = details or {}
        self.status_code = ERROR_CODES.get(code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.detail = message
        super().__init__(detail=message)


def detex_exception_handler(exc: Exception, context: dict) -> Response | None:
    """
    Custom DRF exception handler that returns a unified error response format.

    Response format:
    {
        "error": {
            "code": "ERROR_CODE",
            "message": "Human-readable message",
            "details": {...}
        }
    }
    """
    response = exception_handler(exc, context)

    if response is None:
        logger.exception('Unhandled exception in API view', exc_info=exc)
        return None

    if isinstance(exc, DetexAPIException):
        error_data = {
            'error': {
                'code': exc.error_code,
                'message': str(exc.detail),
                'details': exc.error_details,
            }
        }
    else:
        error_code = 'VALIDATION_ERROR'
        if response.status_code == 401:
            error_code = 'AUTHENTICATION_REQUIRED'
        elif response.status_code == 403:
            error_code = 'PERMISSION_DENIED'
        elif response.status_code == 404:
            error_code = 'NOT_FOUND'
        elif response.status_code == 429:
            error_code = 'API_RATE_LIMIT'

        message = exc.detail if hasattr(exc, 'detail') else str(exc)
        if isinstance(message, dict):
            details = message
            message = 'Validation error.'
        elif isinstance(message, list):
            details = {'errors': message}
            message = 'Validation error.'
        else:
            details = {}

        error_data = {
            'error': {
                'code': error_code,
                'message': str(message),
                'details': details,
            }
        }

    response.data = error_data
    return response
