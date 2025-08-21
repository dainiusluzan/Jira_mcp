"""
Pydantic models for Jira API responses and error handling.
Based on Jira REST API v3 documentation and common response patterns.
"""

from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, HttpUrl
from enum import Enum


class JiraErrorType(str, Enum):
    """Enumeration of common Jira error types."""
    AUTHENTICATION_ERROR = "authentication_error"
    AUTHORIZATION_ERROR = "authorization_error"
    NOT_FOUND_ERROR = "not_found_error"
    VALIDATION_ERROR = "validation_error"
    RATE_LIMIT_ERROR = "rate_limit_error"
    SERVER_ERROR = "server_error"
    UNKNOWN_ERROR = "unknown_error"


class JiraErrorResponse(BaseModel):
    """Model for Jira API error responses."""
    errorMessages: Optional[List[str]] = Field(
        default=None,
        description="List of error messages from Jira"
    )
    errors: Optional[Dict[str, str]] = Field(
        default=None,
        description="Field-specific error messages"
    )
    status_code: int = Field(
        description="HTTP status code of the error response"
    )
    error_type: JiraErrorType = Field(
        description="Categorized error type for easier handling"
    )


class JiraIssueField(BaseModel):
    """Model for Jira issue fields."""
    summary: Optional[str] = Field(
        default=None,
        description="Issue summary/title"
    )
    description: Optional[str] = Field(
        default=None,
        description="Issue description"
    )
    status: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Current status of the issue"
    )
    assignee: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Assigned user information"
    )
    reporter: Optional[Dict[str, Any]] = Field(
        default=None,
        description="User who reported the issue"
    )
    priority: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Issue priority information"
    )
    components: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Components associated with the issue"
    )
    labels: Optional[List[str]] = Field(
        default=None,
        description="Labels attached to the issue"
    )
    created: Optional[str] = Field(
        default=None,
        description="Creation timestamp"
    )
    updated: Optional[str] = Field(
        default=None,
        description="Last update timestamp"
    )
    resolution: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Resolution information if resolved"
    )


class JiraIssue(BaseModel):
    """Model for a complete Jira issue."""
    id: str = Field(
        description="Unique identifier for the issue"
    )
    key: str = Field(
        description="Human-readable issue key (e.g., PROJ-123)"
    )
    self: HttpUrl = Field(
        description="URL to the issue in Jira"
    )
    fields: JiraIssueField = Field(
        description="Issue field data"
    )
    expand: Optional[str] = Field(
        default=None,
        description="Expansion information"
    )


class JiraIssueResponse(BaseModel):
    """Model for successful Jira issue API responses."""
    issue: JiraIssue = Field(
        description="The requested issue data"
    )


class JiraSearchRequest(BaseModel):
    """Model for Jira search requests using JQL."""
    jql: str = Field(
        description="JQL query string"
    )
    startAt: Optional[int] = Field(
        default=0,
        description="Starting index for pagination"
    )
    maxResults: Optional[int] = Field(
        default=50,
        description="Maximum number of results to return"
    )
    fields: Optional[List[str]] = Field(
        default=None,
        description="Specific fields to include in response"
    )
    expand: Optional[List[str]] = Field(
        default=None,
        description="Additional data to expand"
    )


class JiraSearchResponse(BaseModel):
    """Model for Jira search API responses."""
    expand: Optional[str] = Field(
        default=None,
        description="Expansion information"
    )
    startAt: int = Field(
        description="Starting index of results"
    )
    maxResults: int = Field(
        description="Maximum results requested"
    )
    total: int = Field(
        description="Total number of issues matching the query"
    )
    issues: List[JiraIssue] = Field(
        description="List of issues matching the search criteria"
    )


class JiraCreateIssueRequest(BaseModel):
    """Model for creating new Jira issues."""
    fields: Dict[str, Any] = Field(
        description="Issue fields and their values"
    )
    update: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Update operations to perform after creation"
    )


class JiraUpdateIssueRequest(BaseModel):
    """Model for updating existing Jira issues."""
    fields: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Fields to update"
    )
    update: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Update operations to perform"
    )
    notifyUsers: Optional[bool] = Field(
        default=True,
        description="Whether to notify users of changes"
    )


class JiraTransitionRequest(BaseModel):
    """Model for transitioning Jira issue status."""
    transition: Dict[str, Any] = Field(
        description="Transition information"
    )
    fields: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Fields to update during transition"
    )
    update: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Update operations to perform during transition"
    )
    comment: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Comment to add during transition"
    )


class JiraComment(BaseModel):
    """Model for Jira comments."""
    id: Optional[str] = Field(
        default=None,
        description="Comment ID (for existing comments)"
    )
    body: str = Field(
        description="Comment content"
    )
    author: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Comment author information"
    )
    created: Optional[str] = Field(
        default=None,
        description="Creation timestamp"
    )
    updated: Optional[str] = Field(
        default=None,
        description="Last update timestamp"
    )


# Custom exception classes for better error handling
class JiraAuthenticationError(Exception):
    """Raised when authentication fails (401)."""
    pass


class JiraAuthorizationError(Exception):
    """Raised when authorization fails (403)."""
    pass


class JiraNotFoundError(Exception):
    """Raised when a resource is not found (404)."""
    pass


class JiraRateLimitError(Exception):
    """Raised when rate limit is exceeded (429)."""
    pass


class JiraValidationError(Exception):
    """Raised when request validation fails (400)."""
    pass


class JiraServerError(Exception):
    """Raised when Jira server encounters an error (5xx)."""
    pass
