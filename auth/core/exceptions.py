"""
This module handles API exceptions.
"""
from typing import Optional, Any, Dict

from fastapi import HTTPException
from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Model for error details."""
    error_id: Optional[str] = None
    message: str
    code: int
    details: Optional[str] = None


class ApiErrorResponse(BaseModel):
    """Model for API error response."""
    error: ErrorDetail


class ApiError(HTTPException):
    """
    Base class for API exceptions.
    """
    def __init__(
        self,
        message: str,
        details: Optional[Any] = None,
        status_code: Optional[int] = None,
        payload: Optional[Dict] = None
    ):
        """
        Initialize the API error.
        :param message: Error message
        :param details: Additional error details
        :param status_code: HTTP status code
        :param payload: Additional payload data
        """
        self.message = message
        self.details = details or message
        self.status_code = status_code or 500
        self.payload = payload or {}
        
        error_response = ApiErrorResponse(
            error=ErrorDetail(
                message=self.message,
                code=self.status_code,
                details=self.details,
                **self.payload
            )
        )
        super().__init__(status_code=self.status_code, detail=error_response.model_dump())


class BadRequestError(ApiError):
    """
    Exception representing a bad request error (HTTP status code 400).
    """
    def __init__(self, message: str, details: Optional[Any] = None, payload: Optional[Dict] = None):
        super().__init__(message=message, details=details, status_code=400, payload=payload)


class ConflictError(ApiError):
    """
    Exception representing a conflict error (HTTP status code 409).
    """
    def __init__(self, message: str, details: Optional[Any] = None, payload: Optional[Dict] = None):
        super().__init__(message=message, details=details, status_code=409, payload=payload)


class ForbiddenError(ApiError):
    """
    Exception representing a forbidden error (HTTP status code 403).
    """
    def __init__(self, message: str, details: Optional[Any] = None, payload: Optional[Dict] = None):
        super().__init__(message=message, details=details, status_code=403, payload=payload)


class NotFoundError(ApiError):
    """
    Exception representing a not found error (HTTP status code 404).
    """
    def __init__(self, message: str, details: Optional[Any] = None, payload: Optional[Dict] = None):
        super().__init__(message=message, details=details, status_code=404, payload=payload)


class UnauthorizedError(ApiError):
    """
    Exception representing an unauthorized error (HTTP status code 401).
    """
    def __init__(self, message: str, details: Optional[Any] = None, payload: Optional[Dict] = None):
        super().__init__(message=message, details=details, status_code=401, payload=payload)
