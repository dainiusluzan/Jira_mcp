"""
Jira API Utilities Package

This package contains utility functions for error handling,
response parsing, logging, metrics, and other common operations.
"""

from .jira_error_mapper import (
    map_status_code_to_error_type,
    parse_jira_error_response,
    raise_jira_exception_from_response,
    handle_httpx_exception,
    is_retryable_error,
    get_retry_delay,
)

from .logging_config import (
    setup_structured_logging,
    get_logger,
    log_request,
    log_mcp_tool_call,
    log_jira_api_call,
    log_system_event,
    get_module_logger
)

from .metrics import (
    track_http_request,
    track_mcp_tool_call,
    track_jira_api_call,
    track_jira_api_retry,
    track_error,
    track_ticket_operation,
    track_comment_operation,
    update_active_connections,
    update_memory_usage,
    get_metrics,
    get_metrics_content_type,
    create_metrics_response,
    collect_system_metrics,
    track_mcp_tool_metrics,
    track_jira_api_metrics
)

__all__ = [
    # Error mapping utilities
    "map_status_code_to_error_type",
    "parse_jira_error_response", 
    "raise_jira_exception_from_response",
    "handle_httpx_exception",
    "is_retryable_error",
    "get_retry_delay",
    
    # Logging utilities
    "setup_structured_logging",
    "get_logger",
    "log_request",
    "log_mcp_tool_call",
    "log_jira_api_call",
    "log_system_event",
    "get_module_logger",
    
    # Metrics utilities
    "track_http_request",
    "track_mcp_tool_call",
    "track_jira_api_call",
    "track_jira_api_retry",
    "track_error",
    "track_ticket_operation",
    "track_comment_operation",
    "update_active_connections",
    "update_memory_usage",
    "get_metrics",
    "get_metrics_content_type",
    "create_metrics_response",
    "collect_system_metrics",
    "track_mcp_tool_metrics",
    "track_jira_api_metrics"
]
