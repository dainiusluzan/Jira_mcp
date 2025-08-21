"""
Test configuration and fixtures for Jira MCP Server tests.

This module provides common test fixtures and configuration
for all test modules in the test suite.
"""

import pytest
import asyncio
from typing import Dict, Any
from unittest.mock import AsyncMock, MagicMock
import httpx
from config.settings import get_settings


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_jira_response():
    """Mock Jira API response data."""
    return {
        "id": "12345",
        "key": "PROJ-123",
        "self": "https://example.atlassian.net/rest/api/3/issue/12345",
        "fields": {
            "summary": "Test Issue Summary",
            "description": "Test issue description",
            "status": {
                "name": "To Do",
                "id": "10000"
            },
            "assignee": {
                "name": "testuser",
                "displayName": "Test User"
            },
            "reporter": {
                "name": "testuser",
                "displayName": "Test User"
            },
            "priority": {
                "name": "Medium",
                "id": "3"
            },
            "components": [],
            "labels": ["test", "automation"],
            "created": "2024-01-01T10:00:00.000+0000",
            "updated": "2024-01-01T10:00:00.000+0000"
        }
    }


@pytest.fixture
def mock_jira_search_response():
    """Mock Jira search API response data."""
    return {
        "expand": "names,schema",
        "startAt": 0,
        "maxResults": 50,
        "total": 1,
        "issues": [
            {
                "id": "12345",
                "key": "PROJ-123",
                "self": "https://example.atlassian.net/rest/api/3/issue/12345",
                "fields": {
                    "summary": "Test Issue Summary",
                    "status": {"name": "To Do"}
                }
            }
        ]
    }


@pytest.fixture
def mock_jira_error_response():
    """Mock Jira API error response data."""
    return {
        "errorMessages": ["Issue does not exist or you do not have permission to view it."],
        "errors": {}
    }


@pytest.fixture
def mock_httpx_response():
    """Mock httpx response object."""
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 200
    mock_response.json.return_value = {"test": "data"}
    mock_response.request = MagicMock()
    return mock_response


@pytest.fixture
def mock_httpx_error_response():
    """Mock httpx error response object."""
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 404
    mock_response.json.return_value = {
        "errorMessages": ["Issue not found"],
        "errors": {}
    }
    mock_response.request = MagicMock()
    return mock_response


@pytest.fixture
def mock_httpx_client():
    """Mock httpx async client."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.is_closed = False
    mock_client.aclose = AsyncMock()
    return mock_client


@pytest.fixture
def test_settings():
    """Test configuration settings."""
    return {
        "jira_base_url": "https://test.atlassian.net",
        "jira_email": "test@example.com",
        "jira_api_token": "test_token_12345",
        "server_host": "0.0.0.0",
        "server_port": 8000,
        "mcp_server_name": "test-jira-mcp",
        "http_timeout": 30.0,
        "http_max_retries": 3,
        "log_level": "INFO",
        "rate_limit_requests_per_hour": 1000,
        "rate_limit_burst": 10
    }


@pytest.fixture
def sample_jql_query():
    """Sample JQL query for testing."""
    return "project = PROJ AND status = 'To Do'"


@pytest.fixture
def sample_issue_data():
    """Sample issue creation data for testing."""
    return {
        "fields": {
            "project": {"key": "PROJ"},
            "summary": "Test Issue",
            "description": "Test description",
            "issuetype": {"name": "Task"},
            "priority": {"name": "Medium"}
        }
    }


@pytest.fixture
def sample_comment_data():
    """Sample comment data for testing."""
    return {
        "body": "Test comment text"
    }


@pytest.fixture
def sample_transition_data():
    """Sample transition data for testing."""
    return {
        "transitions": [
            {
                "id": "1",
                "name": "To Do",
                "to": {"name": "In Progress"}
            },
            {
                "id": "2", 
                "name": "In Progress",
                "to": {"name": "Done"}
            }
        ]
    }
