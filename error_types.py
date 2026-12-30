"""Shared error categories without GUI or browser dependencies."""
from enum import Enum


class ErrorKind(Enum):
    """Closed set of public error categories."""
    LOGIN_ORIGIN_BLOCKED = 'login_origin_blocked'
    PHONE_NOT_FOUND = 'phone_not_found'
    PRODUCT_NOT_FOUND = 'product_not_found'
    MISSING_CREDENTIALS = 'missing_credentials'
    LOGIN_UNCONFIRMED = 'login_unconfirmed'
    LOGIN_REJECTED = 'login_rejected'
    # Remote service protection requires explicit user intervention.
    CAPTCHA_REQUIRED = 'captcha_required'
    REQUEST_BLOCKED = 'request_blocked'
    SESSION_EXPIRED = 'session_expired'
    ACCESS_DENIED = 'access_denied'
    NETWORK_OFFLINE = 'network_offline'
    SERVER_UNAVAILABLE = 'server_unavailable'
    TIMEOUT = 'timeout'
    INVALID_DATA = 'invalid_data'
    BROWSER_ERROR = 'browser_error'
    OTHER = 'other'


class OperationError(RuntimeError):
    """Operational failure with an explicit public category."""

    def __init__(self, kind: ErrorKind, message: str = ""):
        if type(kind) is not ErrorKind:
            raise TypeError("Invalid error category")
        super().__init__(message)
        self.kind = kind


class InvalidDataError(ValueError):
    """Invalid account data while preserving ValueError compatibility."""

    kind = ErrorKind.INVALID_DATA


def error_kind(error: object) -> ErrorKind:
    """Classify supported exceptions without inspecting their messages."""
    if isinstance(error, (OperationError, InvalidDataError)):
        kind = error.kind
        if type(kind) is ErrorKind:
            return kind
    return ErrorKind.OTHER
