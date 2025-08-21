"""
Services Package for Jira MCP Server

This package contains business logic services for interacting with
external APIs and handling core application functionality.
"""

from .jira_client import (
    JiraClient,
    get_jira_client,
    close_jira_client,
)

__all__ = [
    "JiraClient",
    "get_jira_client",
    "close_jira_client",
]
