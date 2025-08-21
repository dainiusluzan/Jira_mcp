"""
Structured logging configuration for Jira MCP Server.

This module provides structured logging setup using structlog for JSON-formatted logs
and integration with standard Python logging.
"""

import sys
import logging
from typing import Any, Dict, Optional
from datetime import datetime
import structlog
from structlog.types import Processor


def setup_structured_logging(
    log_level: str = "INFO",
    enable_json: bool = True,
    enable_console: bool = True,
    log_file: Optional[str] = None
) -> None:
    """
    Setup structured logging with structlog.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        enable_json: Enable JSON formatting for structured logs
        enable_console: Enable console logging
        log_file: Optional log file path for file logging
    """
    # Convert string log level to logging constant
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Configure standard logging
    logging.basicConfig(
        level=numeric_level,
        format="%(message)s",
        stream=sys.stdout if enable_console else None
    )
    
    # Configure structlog processors
    processors: list[Processor] = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]
    
    if enable_json:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())
    
    # Configure structlog
    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Setup file logging if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(numeric_level)
        
        # Create formatter for file logs
        if enable_json:
            formatter = logging.Formatter('%(message)s')
        else:
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
        
        file_handler.setFormatter(formatter)
        
        # Add handler to root logger
        root_logger = logging.getLogger()
        root_logger.addHandler(file_handler)


def get_logger(name: str) -> structlog.BoundLogger:
    """
    Get a structured logger instance.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Configured structlog logger
    """
    return structlog.get_logger(name)


def log_request(
    logger: structlog.BoundLogger,
    method: str,
    url: str,
    status_code: int,
    response_time: float,
    user_agent: Optional[str] = None,
    client_ip: Optional[str] = None,
    **kwargs: Any
) -> None:
    """
    Log HTTP request details in structured format.
    
    Args:
        logger: Logger instance
        method: HTTP method
        url: Request URL
        status_code: HTTP status code
        response_time: Response time in seconds
        user_agent: User agent string
        client_ip: Client IP address
        **kwargs: Additional fields to log
    """
    log_data = {
        "event": "http_request",
        "method": method,
        "url": url,
        "status_code": status_code,
        "response_time_ms": round(response_time * 1000, 2),
        "user_agent": user_agent,
        "client_ip": client_ip,
        **kwargs
    }
    
    # Log at appropriate level based on status code
    if status_code >= 500:
        logger.error(**log_data)
    elif status_code >= 400:
        logger.warning(**log_data)
    else:
        logger.info(**log_data)


def log_mcp_tool_call(
    logger: structlog.BoundLogger,
    tool_name: str,
    parameters: Dict[str, Any],
    execution_time: float,
    success: bool,
    error_message: Optional[str] = None,
    **kwargs: Any
) -> None:
    """
    Log MCP tool execution details in structured format.
    
    Args:
        logger: Logger instance
        tool_name: Name of the MCP tool
        parameters: Tool parameters
        execution_time: Execution time in seconds
        success: Whether the tool execution was successful
        error_message: Error message if execution failed
        **kwargs: Additional fields to log
    """
    log_data = {
        "event": "mcp_tool_call",
        "tool_name": tool_name,
        "parameters": parameters,
        "execution_time_ms": round(execution_time * 1000, 2),
        "success": success,
        "error_message": error_message,
        **kwargs
    }
    
    if success:
        logger.info(**log_data)
    else:
        logger.error(**log_data)


def log_jira_api_call(
    logger: structlog.BoundLogger,
    endpoint: str,
    method: str,
    status_code: int,
    response_time: float,
    retry_count: int = 0,
    error_message: Optional[str] = None,
    **kwargs: Any
) -> None:
    """
    Log Jira API call details in structured format.
    
    Args:
        logger: Logger instance
        endpoint: Jira API endpoint
        method: HTTP method
        status_code: HTTP status code
        response_time: Response time in seconds
        retry_count: Number of retries attempted
        error_message: Error message if call failed
        **kwargs: Additional fields to log
    """
    log_data = {
        "event": "jira_api_call",
        "endpoint": endpoint,
        "method": method,
        "status_code": status_code,
        "response_time_ms": round(response_time * 1000, 2),
        "retry_count": retry_count,
        "error_message": error_message,
        **kwargs
    }
    
    if status_code >= 500:
        logger.error(**log_data)
    elif status_code >= 400:
        logger.warning(**log_data)
    else:
        logger.info(**log_data)


def log_system_event(
    logger: structlog.BoundLogger,
    event_type: str,
    message: str,
    level: str = "INFO",
    **kwargs: Any
) -> None:
    """
    Log system events in structured format.
    
    Args:
        logger: Logger instance
        event_type: Type of system event
        message: Event message
        level: Log level (INFO, WARNING, ERROR, CRITICAL)
        **kwargs: Additional fields to log
    """
    log_data = {
        "event": "system_event",
        "event_type": event_type,
        "message": message,
        **kwargs
    }
    
    log_method = getattr(logger, level.lower(), logger.info)
    log_method(**log_data)


# Convenience function for getting logger with module name
def get_module_logger() -> structlog.BoundLogger:
    """
    Get a logger for the current module.
    
    Returns:
        Configured structlog logger for the calling module
    """
    import inspect
    frame = inspect.currentframe()
    try:
        module_name = frame.f_back.f_globals.get('__name__', 'unknown')
    finally:
        del frame
    return get_logger(module_name)
