"""
Tests for Jira data models and validation.

This module tests the Pydantic models used for Jira API
request/response handling and validation.
"""

import pytest
from pydantic import ValidationError
from models.jira_models import (
    JiraErrorType,
    JiraErrorResponse,
    JiraIssueField,
    JiraIssue,
    JiraIssueResponse,
    JiraSearchRequest,
    JiraSearchResponse,
    JiraCreateIssueRequest,
    JiraUpdateIssueRequest,
    JiraTransitionRequest,
    JiraComment,
)


class TestJiraErrorType:
    """Test JiraErrorType enumeration."""
    
    def test_error_type_values(self):
        """Test that all error types have correct values."""
        assert JiraErrorType.AUTHENTICATION_ERROR == "authentication_error"
        assert JiraErrorType.AUTHORIZATION_ERROR == "authorization_error"
        assert JiraErrorType.NOT_FOUND_ERROR == "not_found_error"
        assert JiraErrorType.VALIDATION_ERROR == "validation_error"
        assert JiraErrorType.RATE_LIMIT_ERROR == "rate_limit_error"
        assert JiraErrorType.SERVER_ERROR == "server_error"
        assert JiraErrorType.UNKNOWN_ERROR == "unknown_error"
    
    def test_error_type_count(self):
        """Test that we have the expected number of error types."""
        error_types = list(JiraErrorType)
        assert len(error_types) == 7


class TestJiraErrorResponse:
    """Test JiraErrorResponse model."""
    
    def test_valid_error_response(self):
        """Test creating a valid error response."""
        error_response = JiraErrorResponse(
            errorMessages=["Test error message"],
            errors={"field": "Field error"},
            status_code=400,
            error_type=JiraErrorType.VALIDATION_ERROR
        )
        
        assert error_response.errorMessages == ["Test error message"]
        assert error_response.errors == {"field": "Field error"}
        assert error_response.status_code == 400
        assert error_response.error_type == JiraErrorType.VALIDATION_ERROR
    
    def test_error_response_without_optional_fields(self):
        """Test creating error response without optional fields."""
        error_response = JiraErrorResponse(
            status_code=500,
            error_type=JiraErrorType.SERVER_ERROR
        )
        
        assert error_response.errorMessages is None
        assert error_response.errors is None
        assert error_response.status_code == 500
        assert error_response.error_type == JiraErrorType.SERVER_ERROR
    
    def test_error_response_required_fields(self):
        """Test that required fields are enforced."""
        with pytest.raises(ValidationError):
            JiraErrorResponse(
                # Missing status_code and error_type
                errorMessages=["Test"]
            )


class TestJiraIssueField:
    """Test JiraIssueField model."""
    
    def test_valid_issue_field(self):
        """Test creating a valid issue field."""
        issue_field = JiraIssueField(
            summary="Test Summary",
            description="Test Description",
            status={"name": "To Do", "id": "10000"},
            assignee={"name": "testuser", "displayName": "Test User"},
            priority={"name": "High", "id": "1"},
            labels=["test", "automation"],
            created="2024-01-01T10:00:00.000+0000",
            updated="2024-01-01T10:00:00.000+0000"
        )
        
        assert issue_field.summary == "Test Summary"
        assert issue_field.description == "Test Description"
        assert issue_field.status["name"] == "To Do"
        assert issue_field.assignee["name"] == "testuser"
        assert issue_field.priority["name"] == "High"
        assert "test" in issue_field.labels
        assert issue_field.created == "2024-01-01T10:00:00.000+0000"
    
    def test_issue_field_with_minimal_data(self):
        """Test creating issue field with minimal required data."""
        issue_field = JiraIssueField()
        
        # All fields should be optional
        assert issue_field.summary is None
        assert issue_field.description is None
        assert issue_field.status is None


class TestJiraIssue:
    """Test JiraIssue model."""
    
    def test_valid_issue(self):
        """Test creating a valid issue."""
        issue = JiraIssue(
            id="12345",
            key="PROJ-123",
            self="https://example.atlassian.net/rest/api/3/issue/12345",
            fields=JiraIssueField(
                summary="Test Issue",
                status={"name": "To Do"}
            )
        )
        
        assert issue.id == "12345"
        assert issue.key == "PROJ-123"
        assert "atlassian.net" in str(issue.self)
        assert issue.fields.summary == "Test Issue"
        assert issue.fields.status["name"] == "To Do"
    
    def test_issue_required_fields(self):
        """Test that required fields are enforced."""
        with pytest.raises(ValidationError):
            JiraIssue(
                # Missing required fields
                id="12345"
            )


class TestJiraSearchRequest:
    """Test JiraSearchRequest model."""
    
    def test_valid_search_request(self):
        """Test creating a valid search request."""
        search_request = JiraSearchRequest(
            jql="project = PROJ AND status = 'To Do'",
            startAt=0,
            maxResults=25,
            fields=["summary", "status", "assignee"],
            expand=["transitions", "changelog"]
        )
        
        assert search_request.jql == "project = PROJ AND status = 'To Do'"
        assert search_request.startAt == 0
        assert search_request.maxResults == 25
        assert "summary" in search_request.fields
        assert "transitions" in search_request.expand
    
    def test_search_request_defaults(self):
        """Test search request with default values."""
        search_request = JiraSearchRequest(
            jql="project = PROJ"
        )
        
        assert search_request.startAt == 0
        assert search_request.maxResults == 50
        assert search_request.fields is None
        assert search_request.expand is None
    
    def test_search_request_required_fields(self):
        """Test that JQL is required."""
        with pytest.raises(ValidationError):
            JiraSearchRequest(
                # Missing JQL
                startAt=0,
                maxResults=25
            )


class TestJiraSearchResponse:
    """Test JiraSearchResponse model."""
    
    def test_valid_search_response(self):
        """Test creating a valid search response."""
        search_response = JiraSearchResponse(
            expand="names,schema",
            startAt=0,
            maxResults=50,
            total=1,
            issues=[
                JiraIssue(
                    id="12345",
                    key="PROJ-123",
                    self="https://example.atlassian.net/rest/api/3/issue/12345",
                    fields=JiraIssueField(summary="Test Issue")
                )
            ]
        )
        
        assert search_response.startAt == 0
        assert search_response.maxResults == 50
        assert search_response.total == 1
        assert len(search_response.issues) == 1
        assert search_response.issues[0].key == "PROJ-123"


class TestJiraCreateIssueRequest:
    """Test JiraCreateIssueRequest model."""
    
    def test_valid_create_request(self):
        """Test creating a valid create issue request."""
        create_request = JiraCreateIssueRequest(
            fields={
                "project": {"key": "PROJ"},
                "summary": "Test Issue",
                "description": "Test description",
                "issuetype": {"name": "Task"}
            }
        )
        
        assert create_request.fields["project"]["key"] == "PROJ"
        assert create_request.fields["summary"] == "Test Issue"
        assert create_request.update is None
    
    def test_create_request_with_update(self):
        """Test create request with update operations."""
        create_request = JiraCreateIssueRequest(
            fields={"project": {"key": "PROJ"}},
            update={"comment": [{"add": {"body": "Initial comment"}}]}
        )
        
        assert create_request.update is not None
        assert "comment" in create_request.update


class TestJiraUpdateIssueRequest:
    """Test JiraUpdateIssueRequest model."""
    
    def test_valid_update_request(self):
        """Test creating a valid update issue request."""
        update_request = JiraUpdateIssueRequest(
            fields={"summary": "Updated Summary"},
            update={"comment": [{"add": {"body": "Update comment"}}]},
            notifyUsers=True
        )
        
        assert update_request.fields["summary"] == "Updated Summary"
        assert "comment" in update_request.update
        assert update_request.notifyUsers is True
    
    def test_update_request_defaults(self):
        """Test update request with default values."""
        update_request = JiraUpdateIssueRequest(
            fields={"summary": "Test"}
        )
        
        assert update_request.update is None
        assert update_request.notifyUsers is True


class TestJiraTransitionRequest:
    """Test JiraTransitionRequest model."""
    
    def test_valid_transition_request(self):
        """Test creating a valid transition request."""
        transition_request = JiraTransitionRequest(
            transition={"id": "1", "name": "Start Progress"},
            fields={"assignee": {"name": "newuser"}},
            comment={"body": "Starting work on this issue"}
        )
        
        assert transition_request.transition["id"] == "1"
        assert transition_request.fields["assignee"]["name"] == "newuser"
        assert transition_request.comment["body"] == "Starting work on this issue"


class TestJiraComment:
    """Test JiraComment model."""
    
    def test_valid_comment(self):
        """Test creating a valid comment."""
        comment = JiraComment(
            body="Test comment body",
            author={"name": "testuser", "displayName": "Test User"},
            created="2024-01-01T10:00:00.000+0000"
        )
        
        assert comment.body == "Test comment body"
        assert comment.author["name"] == "testuser"
        assert comment.created == "2024-01-01T10:00:00.000+0000"
        assert comment.id is None  # Optional field
    
    def test_comment_required_fields(self):
        """Test that comment body is required."""
        with pytest.raises(ValidationError):
            JiraComment(
                # Missing body
                author={"name": "testuser"}
            )
