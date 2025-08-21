"""
Tests for utility functions and error handling.

This module tests the utility functions used for error handling,
Jira API response parsing, and retry logic.
"""

import pytest
from utils.jira_error_mapper import (
    handle_httpx_exception,
    is_retryable_error,
    get_retry_delay,
    parse_jira_error_response,
)
from models.jira_models import JiraErrorType, JiraErrorResponse


class TestErrorMapping:
    """Test error mapping utilities."""
    
    def test_map_status_code_to_error_type(self):
        """Test mapping of HTTP status codes to error types."""
        # Test authentication errors
        assert map_status_code_to_error_type(401) == JiraErrorType.AUTHENTICATION_ERROR
        assert map_status_code_to_error_type(403) == JiraErrorType.AUTHORIZATION_ERROR
        
        # Test not found errors
        assert map_status_code_to_error_type(404) == JiraErrorType.NOT_FOUND_ERROR
        
        # Test validation errors
        assert map_status_code_to_error_type(400) == JiraErrorType.VALIDATION_ERROR
        
        # Test rate limiting
        assert map_status_code_to_error_type(429) == JiraErrorType.RATE_LIMIT_ERROR
        
        # Test server errors
        assert map_status_code_to_error_type(500) == JiraErrorType.SERVER_ERROR
        assert map_status_code_to_error_type(502) == JiraErrorType.SERVER_ERROR
        assert map_status_code_to_error_type(503) == JiraErrorType.SERVER_ERROR
        
        # Test unknown errors
        assert map_status_code_to_error_type(418) == JiraErrorType.UNKNOWN_ERROR
        assert map_status_code_to_error_type(999) == JiraErrorType.SERVER_ERROR  # 999 >= 500
    
    def test_is_retryable_error(self):
        """Test identification of retryable errors."""
        # Test retryable errors
        assert is_retryable_error(429) is True  # Rate limiting
        assert is_retryable_error(500) is True  # Server error
        assert is_retryable_error(502) is True  # Bad gateway
        assert is_retryable_error(503) is True  # Service unavailable
        assert is_retryable_error(504) is True  # Gateway timeout
        
        # Test non-retryable errors
        assert is_retryable_error(400) is False  # Bad request
        assert is_retryable_error(401) is False  # Unauthorized
        assert is_retryable_error(403) is False  # Forbidden
        assert is_retryable_error(404) is False  # Not found
        assert is_retryable_error(422) is False  # Unprocessable entity
    
    def test_get_retry_delay(self):
        """Test retry delay calculation with exponential backoff."""
        # Test normal retry delays
        assert get_retry_delay(500, 1) == 1.0  # First attempt
        assert get_retry_delay(500, 2) == 2.0  # Second attempt
        assert get_retry_delay(500, 3) == 4.0  # Third attempt
        assert get_retry_delay(500, 4) == 8.0  # Fourth attempt
        
        # Test rate limiting delays (longer base delay)
        assert get_retry_delay(429, 1) == 5.0  # First attempt
        assert get_retry_delay(429, 2) == 10.0  # Second attempt
        assert get_retry_delay(429, 3) == 20.0  # Third attempt
        
        # Test maximum delay cap
        assert get_retry_delay(500, 10) == 60.0  # Capped at 60 seconds
        assert get_retry_delay(429, 10) == 60.0  # Capped at 60 seconds


class TestErrorResponseParsing:
    """Test error response parsing utilities."""
    
    def test_parse_jira_error_response(self, mock_httpx_response):
        """Test parsing of Jira error responses."""
        # Mock response with error data
        mock_httpx_response.status_code = 404
        error_data = {
            "errorMessages": ["Issue not found"],
            "errors": {"issue": "Invalid issue key"}
        }
        
        result = parse_jira_error_response(mock_httpx_response, error_data)
        
        assert isinstance(result, JiraErrorResponse)
        assert result.status_code == 404
        assert result.error_type == JiraErrorType.NOT_FOUND_ERROR
        assert result.errorMessages == ["Issue not found"]
        assert result.errors == {"issue": "Invalid issue key"}
    
    def test_parse_jira_error_response_no_data(self, mock_httpx_response):
        """Test parsing when no error data is provided."""
        mock_httpx_response.status_code = 500
        
        result = parse_jira_error_response(mock_httpx_response)
        
        assert isinstance(result, JiraErrorResponse)
        assert result.status_code == 500
        assert result.error_type == JiraErrorType.SERVER_ERROR
        assert result.errorMessages == []  # Defaults to empty list
        assert result.errors == {}  # Defaults to empty dict
    
    def test_parse_jira_error_response_json_error(self, mock_httpx_response):
        """Test parsing when JSON parsing fails."""
        mock_httpx_response.status_code = 400
        mock_httpx_response.json.side_effect = Exception("JSON parse error")
        
        result = parse_jira_error_response(mock_httpx_response)
        
        assert isinstance(result, JiraErrorResponse)
        assert result.status_code == 400
        assert result.error_type == JiraErrorType.VALIDATION_ERROR
        assert result.errorMessages == []  # Defaults to empty list when JSON fails
        assert result.errors == {}  # Defaults to empty dict when JSON fails


class TestExceptionHandling:
    """Test exception handling utilities."""
    
    def test_raise_jira_exception_from_response_400(self, mock_httpx_response):
        """Test raising validation error for 400 status."""
        mock_httpx_response.status_code = 400
        error_data = {"errorMessages": ["Invalid request"]}
        
        with pytest.raises(Exception) as exc_info:
            raise_jira_exception_from_response(mock_httpx_response, error_data)
        
        assert "Validation error" in str(exc_info.value)
    
    def test_raise_jira_exception_from_response_401(self, mock_httpx_response):
        """Test raising authentication error for 401 status."""
        mock_httpx_response.status_code = 401
        error_data = {"errorMessages": ["Invalid credentials"]}
        
        with pytest.raises(Exception) as exc_info:
            raise_jira_exception_from_response(mock_httpx_response, error_data)
        
        assert "Authentication failed" in str(exc_info.value)
    
    def test_raise_jira_exception_from_response_403(self, mock_httpx_response):
        """Test raising authorization error for 403 status."""
        mock_httpx_response.status_code = 403
        error_data = {"errorMessages": ["Insufficient permissions"]}
        
        with pytest.raises(Exception) as exc_info:
            raise_jira_exception_from_response(mock_httpx_response, error_data)
        
        assert "Authorization failed" in str(exc_info.value)
    
    def test_raise_jira_exception_from_response_404(self, mock_httpx_response):
        """Test raising not found error for 404 status."""
        mock_httpx_response.status_code = 404
        error_data = {"errorMessages": ["Resource not found"]}
        
        with pytest.raises(Exception) as exc_info:
            raise_jira_exception_from_response(mock_httpx_response, error_data)
        
        assert "Resource not found" in str(exc_info.value)
    
    def test_raise_jira_exception_from_response_429(self, mock_httpx_response):
        """Test raising rate limit error for 429 status."""
        mock_httpx_response.status_code = 429
        error_data = {"errorMessages": ["Rate limit exceeded"]}
        
        with pytest.raises(Exception) as exc_info:
            raise_jira_exception_from_response(mock_httpx_response, error_data)
        
        assert "Rate limit exceeded" in str(exc_info.value)
    
    def test_raise_jira_exception_from_response_500(self, mock_httpx_response):
        """Test raising server error for 500 status."""
        mock_httpx_response.status_code = 500
        error_data = {"errorMessages": ["Internal server error"]}
        
        with pytest.raises(Exception) as exc_info:
            raise_jira_exception_from_response(mock_httpx_response, error_data)
        
        assert "Server error" in str(exc_info.value)
    
    def test_raise_jira_exception_from_response_unknown(self, mock_httpx_response):
        """Test raising generic error for unknown status codes."""
        mock_httpx_response.status_code = 418  # I'm a teapot
        error_data = {"errorMessages": ["Unknown error"]}
        
        with pytest.raises(Exception) as exc_info:
            raise_jira_exception_from_response(mock_httpx_response, error_data)
        
        assert "Unexpected error" in str(exc_info.value)
        assert "HTTP 418" in str(exc_info.value)


class TestHttpxExceptionHandling:
    """Test httpx exception handling utilities."""
    
    def test_handle_httpx_exception(self, mock_httpx_error_response):
        """Test handling of httpx HTTPStatusError."""
        # Create a mock HTTPStatusError
        mock_exception = httpx.HTTPStatusError(
            "HTTP 404",
            request=MagicMock(),
            response=mock_httpx_error_response
        )
        
        with pytest.raises(Exception) as exc_info:
            handle_httpx_exception(mock_exception)
        
        assert "Resource not found" in str(exc_info.value)
