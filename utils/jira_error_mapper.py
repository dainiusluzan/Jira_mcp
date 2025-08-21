"""
Utility functions for mapping Jira API errors and parsing responses.
"""

import httpx
from typing import Dict, Any, Optional
from models.jira_models import (
    JiraErrorResponse,
    JiraErrorType,
    JiraAuthenticationError,
    JiraAuthorizationError,
    JiraNotFoundError,
    JiraRateLimitError,
    JiraValidationError,
    JiraServerError,
)


def map_status_code_to_error_type(status_code: int) -> JiraErrorType:
    """
    Map HTTP status codes to Jira error types.
    
    Args:
        status_code: HTTP status code from the response
        
    Returns:
        JiraErrorType enum value
    """
    if status_code == 400:
        return JiraErrorType.VALIDATION_ERROR
    elif status_code == 401:
        return JiraErrorType.AUTHENTICATION_ERROR
    elif status_code == 403:
        return JiraErrorType.AUTHORIZATION_ERROR
    elif status_code == 404:
        return JiraErrorType.NOT_FOUND_ERROR
    elif status_code == 429:
        return JiraErrorType.RATE_LIMIT_ERROR
    elif status_code >= 500:
        return JiraErrorType.SERVER_ERROR
    else:
        return JiraErrorType.UNKNOWN_ERROR


def parse_jira_error_response(
    response: httpx.Response,
    error_data: Optional[Dict[str, Any]] = None
) -> JiraErrorResponse:
    """
    Parse Jira API error response into a structured error model.
    
    Args:
        response: httpx Response object
        error_data: Optional parsed JSON error data
        
    Returns:
        JiraErrorResponse model with structured error information
    """
    if error_data is None:
        try:
            error_data = response.json()
        except Exception:
            error_data = {}
    
    error_type = map_status_code_to_error_type(response.status_code)
    
    return JiraErrorResponse(
        errorMessages=error_data.get("errorMessages", []),
        errors=error_data.get("errors", {}),
        status_code=response.status_code,
        error_type=error_type
    )


def raise_jira_exception_from_response(
    response: httpx.Response,
    error_data: Optional[Dict[str, Any]] = None
) -> None:
    """
    Raise appropriate Jira exception based on HTTP response.
    
    Args:
        response: httpx Response object
        error_data: Optional parsed JSON error data
        
    Raises:
        Appropriate Jira exception based on status code
    """
    error_response = parse_jira_error_response(response, error_data)
    
    if error_response.status_code == 400:
        raise JiraValidationError(
            f"Validation error: {error_response.errorMessages or 'Invalid request'}"
        )
    elif error_response.status_code == 401:
        raise JiraAuthenticationError(
            f"Authentication failed: {error_response.errorMessages or 'Invalid credentials'}"
        )
    elif error_response.status_code == 403:
        raise JiraAuthorizationError(
            f"Authorization failed: {error_response.errorMessages or 'Insufficient permissions'}"
        )
    elif error_response.status_code == 404:
        raise JiraNotFoundError(
            f"Resource not found: {error_response.errorMessages or 'Requested resource does not exist'}"
        )
    elif error_response.status_code == 429:
        raise JiraRateLimitError(
            f"Rate limit exceeded: {error_response.errorMessages or 'Too many requests'}"
        )
    elif error_response.status_code >= 500:
        raise JiraServerError(
            f"Server error: {error_response.errorMessages or 'Internal server error'}"
        )
    else:
        # For unexpected status codes, raise a generic error
        raise Exception(
            f"Unexpected error (HTTP {error_response.status_code}): "
            f"{error_response.errorMessages or 'Unknown error occurred'}"
        )


def handle_httpx_exception(exception: httpx.HTTPStatusError) -> None:
    """
    Handle httpx.HTTPStatusError and convert to appropriate Jira exception.
    
    Args:
        exception: httpx.HTTPStatusError that was raised
        
    Raises:
        Appropriate Jira exception based on status code
    """
    raise_jira_exception_from_response(exception.response)


def is_retryable_error(status_code: int) -> bool:
    """
    Determine if an error is retryable.
    
    Args:
        status_code: HTTP status code
        
    Returns:
        True if the error is retryable, False otherwise
    """
    # Retry on server errors (5xx) and rate limiting (429)
    return status_code >= 500 or status_code == 429


def get_retry_delay(status_code: int, attempt: int = 1) -> float:
    """
    Calculate retry delay with exponential backoff.
    
    Args:
        status_code: HTTP status code
        attempt: Current retry attempt number
        
    Returns:
        Delay in seconds before next retry
    """
    base_delay = 1.0  # 1 second base delay
    
    if status_code == 429:
        # Rate limiting: longer delay
        base_delay = 5.0
    
    # Exponential backoff: base_delay * 2^(attempt-1)
    delay = base_delay * (2 ** (attempt - 1))
    
    # Cap at 60 seconds
    return min(delay, 60.0)
