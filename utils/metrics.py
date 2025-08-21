"""
Metrics collection for Jira MCP Server using Prometheus.

This module provides metrics collection for monitoring server performance,
MCP tool usage, and Jira API interactions.
"""

from prometheus_client import (
    Counter, Histogram, Gauge, Summary, generate_latest,
    CONTENT_TYPE_LATEST, REGISTRY
)
from typing import Dict, Any, Optional
import time
from functools import wraps


# HTTP request metrics
HTTP_REQUESTS_TOTAL = Counter(
    'http_requests_total',
    'Total number of HTTP requests',
    ['method', 'endpoint', 'status_code']
)

HTTP_REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

# MCP tool metrics
MCP_TOOL_CALLS_TOTAL = Counter(
    'mcp_tool_calls_total',
    'Total number of MCP tool calls',
    ['tool_name', 'status']
)

MCP_TOOL_EXECUTION_DURATION = Histogram(
    'mcp_tool_execution_duration_seconds',
    'MCP tool execution duration in seconds',
    ['tool_name']
)

# Jira API metrics
JIRA_API_CALLS_TOTAL = Counter(
    'jira_api_calls_total',
    'Total number of Jira API calls',
    ['endpoint', 'method', 'status_code']
)

JIRA_API_CALL_DURATION = Histogram(
    'jira_api_call_duration_seconds',
    'Jira API call duration in seconds',
    ['endpoint', 'method']
)

JIRA_API_RETRIES_TOTAL = Counter(
    'jira_api_retries_total',
    'Total number of Jira API retries',
    ['endpoint', 'method']
)

# System metrics
ACTIVE_CONNECTIONS = Gauge(
    'active_connections',
    'Number of active connections'
)

MEMORY_USAGE_BYTES = Gauge(
    'memory_usage_bytes',
    'Current memory usage in bytes'
)

# Error metrics
ERRORS_TOTAL = Counter(
    'errors_total',
    'Total number of errors',
    ['error_type', 'component']
)

# Business metrics
TICKETS_PROCESSED_TOTAL = Counter(
    'tickets_processed_total',
    'Total number of tickets processed',
    ['operation', 'status']
)

COMMENTS_PROCESSED_TOTAL = Counter(
    'comments_processed_total',
    'Total number of comments processed',
    ['operation', 'status']
)


def track_http_request(method: str, endpoint: str, status_code: int, duration: float) -> None:
    """
    Track HTTP request metrics.
    
    Args:
        method: HTTP method
        endpoint: Request endpoint
        status_code: HTTP status code
        duration: Request duration in seconds
    """
    HTTP_REQUESTS_TOTAL.labels(method=method, endpoint=endpoint, status_code=status_code).inc()
    HTTP_REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration)


def track_mcp_tool_call(tool_name: str, success: bool, duration: float) -> None:
    """
    Track MCP tool call metrics.
    
    Args:
        tool_name: Name of the MCP tool
        success: Whether the tool call was successful
        duration: Execution duration in seconds
    """
    status = "success" if success else "error"
    MCP_TOOL_CALLS_TOTAL.labels(tool_name=tool_name, status=status).inc()
    MCP_TOOL_EXECUTION_DURATION.labels(tool_name=tool_name).observe(duration)


def track_jira_api_call(endpoint: str, method: str, status_code: int, duration: float) -> None:
    """
    Track Jira API call metrics.
    
    Args:
        endpoint: Jira API endpoint
        method: HTTP method
        status_code: HTTP status code
        duration: Call duration in seconds
    """
    JIRA_API_CALLS_TOTAL.labels(endpoint=endpoint, method=method, status_code=status_code).inc()
    JIRA_API_CALL_DURATION.labels(endpoint=endpoint, method=method).observe(duration)


def track_jira_api_retry(endpoint: str, method: str) -> None:
    """
    Track Jira API retry metrics.
    
    Args:
        endpoint: Jira API endpoint
        method: HTTP method
    """
    JIRA_API_RETRIES_TOTAL.labels(endpoint=endpoint, method=method).inc()


def track_error(error_type: str, component: str) -> None:
    """
    Track error metrics.
    
    Args:
        error_type: Type of error
        component: Component where error occurred
    """
    ERRORS_TOTAL.labels(error_type=error_type, component=component).inc()


def track_ticket_operation(operation: str, status: str) -> None:
    """
    Track ticket operation metrics.
    
    Args:
        operation: Type of operation (create, read, update, delete)
        status: Operation status (success, error)
    """
    TICKETS_PROCESSED_TOTAL.labels(operation=operation, status=status).inc()


def track_comment_operation(operation: str, status: str) -> None:
    """
    Track comment operation metrics.
    
    Args:
        operation: Type of operation (create, read, update, delete)
        status: Operation status (success, error)
    """
    COMMENTS_PROCESSED_TOTAL.labels(operation=operation, status=status).inc()


def update_active_connections(count: int) -> None:
    """
    Update active connections gauge.
    
    Args:
        count: Number of active connections
    """
    ACTIVE_CONNECTIONS.set(count)


def update_memory_usage(bytes_used: int) -> None:
    """
    Update memory usage gauge.
    
    Args:
        bytes_used: Memory usage in bytes
    """
    MEMORY_USAGE_BYTES.set(bytes_used)


def get_metrics() -> bytes:
    """
    Get Prometheus metrics in text format.
    
    Returns:
        Metrics data in Prometheus text format
    """
    return generate_latest(REGISTRY)


def get_metrics_content_type() -> str:
    """
    Get the content type for Prometheus metrics.
    
    Returns:
        Content type string
    """
    return CONTENT_TYPE_LATEST


# Decorators for easy metric tracking

def track_function_metrics(metric_function, *labels):
    """
    Decorator to track function execution metrics.
    
    Args:
        metric_function: Function to call for tracking
        *labels: Label values for the metric
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                metric_function(*labels, True, duration)
                return result
            except Exception as e:
                duration = time.time() - start_time
                metric_function(*labels, False, duration)
                raise
        return wrapper
    return decorator


def track_mcp_tool_metrics(tool_name: str):
    """
    Decorator to track MCP tool metrics.
    
    Args:
        tool_name: Name of the MCP tool
    """
    return track_function_metrics(track_mcp_tool_call, tool_name)


def track_jira_api_metrics(endpoint: str, method: str):
    """
    Decorator to track Jira API metrics.
    
    Args:
        endpoint: Jira API endpoint
        method: HTTP method
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                # Note: We can't get status_code from the decorator
                # This would need to be called explicitly in the function
                return result
            except Exception as e:
                duration = time.time() - start_time
                # Track as error
                track_jira_api_call(endpoint, method, 500, duration)
                raise
        return wrapper
    return decorator


# System metrics collection

def collect_system_metrics() -> None:
    """
    Collect and update system metrics.
    This should be called periodically (e.g., every 30 seconds).
    """
    try:
        import psutil
        process = psutil.Process()
        
        # Update memory usage
        memory_info = process.memory_info()
        update_memory_usage(memory_info.rss)
        
        # Update connection count (if available)
        try:
            connections = process.connections()
            update_active_connections(len(connections))
        except (psutil.AccessDenied, psutil.ZombieProcess):
            # Can't access connection info, set to 0
            update_active_connections(0)
            
    except ImportError:
        # psutil not available, skip system metrics
        pass
    except Exception:
        # Ignore errors in metrics collection
        pass


# Metrics endpoint helper

def create_metrics_response() -> Dict[str, Any]:
    """
    Create a response for the metrics endpoint.
    
    Returns:
        Dictionary with metrics data and content type
    """
    return {
        "content": get_metrics(),
        "content_type": get_metrics_content_type()
    }
