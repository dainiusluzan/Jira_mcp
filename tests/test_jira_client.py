"""
Tests for Jira client service.

This module tests the JiraClient class and its methods
for interacting with the Jira REST API.
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
from services.jira_client import JiraClient
from models.jira_models import JiraErrorType


@pytest_asyncio.fixture
async def jira_client():
    """Create a Jira client instance for testing."""
    # Mock the settings to avoid requiring real environment variables
    with patch('services.jira_client.get_settings') as mock_settings:
        mock_settings.return_value = MagicMock(
            jira_base_url="https://test.atlassian.net",
            jira_email="test@example.com",
            jira_api_token="test_token_12345",
            http_timeout=30.0,
            http_max_retries=3
        )
        client = JiraClient()
        yield client
        await client.close()


class TestJiraClientInitialization:
    """Test Jira client initialization and configuration."""
    
    def test_client_initialization(self, jira_client):
        """Test that client initializes correctly."""
        assert jira_client is not None
        assert jira_client._auth_header is not None
        assert "Basic " in jira_client._auth_header
    
    def test_auth_header_creation(self, jira_client):
        """Test Basic Auth header creation."""
        # The header should be Base64 encoded "test@example.com:test_token_12345"
        assert jira_client._auth_header.startswith("Basic ")
        
        # Decode and verify the credentials
        import base64
        encoded_part = jira_client._auth_header.replace("Basic ", "")
        decoded = base64.b64decode(encoded_part).decode()
        assert decoded == "test@example.com:test_token_12345"


class TestJiraClientHTTPClient:
    """Test HTTP client management."""
    
    @pytest.mark.asyncio
    async def test_get_client_creates_new_client(self, jira_client):
        """Test that get_client creates a new client when none exists."""
        client = await jira_client._get_client()
        assert client is not None
        assert isinstance(client, httpx.AsyncClient)
    
    @pytest.mark.asyncio
    async def test_get_client_reuses_existing_client(self, jira_client):
        """Test that get_client reuses existing client."""
        client1 = await jira_client._get_client()
        client2 = await jira_client._get_client()
        assert client1 is client2
    
    @pytest.mark.asyncio
    async def test_close_client(self, jira_client):
        """Test that client can be closed properly."""
        # Get a client first
        await jira_client._get_client()
        
        # Close the client
        await jira_client.close()
        
        # Verify client is closed
        assert jira_client._client is None


class TestJiraClientRequestHandling:
    """Test HTTP request handling and retry logic."""
    
    @pytest.mark.asyncio
    async def test_make_request_success(self, jira_client):
        """Test successful request handling."""
        # Mock the HTTP client
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.is_closed = False
        
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {"success": True}
        mock_response.request = MagicMock()
        
        mock_client.request.return_value = mock_response
        
        with patch.object(jira_client, '_get_client', return_value=mock_client):
            response = await jira_client._make_request("GET", "/test")
            
            assert response.status_code == 200
            assert response.json() == {"success": True}
    
    @pytest.mark.asyncio
    async def test_make_request_retry_on_server_error(self, jira_client):
        """Test retry logic for server errors."""
        # Mock the HTTP client
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.is_closed = False
        
        # First response: server error, second response: success
        mock_response_error = MagicMock(spec=httpx.Response)
        mock_response_error.status_code = 500
        mock_response_error.json.return_value = {"error": "Server error"}
        mock_response_error.request = MagicMock()
        
        mock_response_success = MagicMock(spec=httpx.Response)
        mock_response_success.status_code = 200
        mock_response_success.json.return_value = {"success": True}
        mock_response_success.request = MagicMock()
        
        mock_client.request.side_effect = [mock_response_error, mock_response_success]
        
        with patch.object(jira_client, '_get_client', return_value=mock_client):
            response = await jira_client._make_request("GET", "/test")
            
            # Should have made 2 requests due to retry
            assert mock_client.request.call_count == 2
            assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_make_request_no_retry_on_client_error(self, jira_client):
        """Test that client errors are not retried."""
        # Mock the HTTP client
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.is_closed = False
        
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 400
        mock_response.json.return_value = {"error": "Bad request"}
        mock_response.request = MagicMock()
        
        mock_client.request.return_value = mock_response
        
        with patch.object(jira_client, '_get_client', return_value=mock_client):
            with pytest.raises(Exception) as exc_info:
                await jira_client._make_request("GET", "/test")
            
            # Should have made only 1 request (no retry)
            assert mock_client.request.call_count == 1
            assert "Validation error" in str(exc_info.value)


class TestJiraClientIssueOperations:
    """Test Jira issue operations."""
    
    @pytest.mark.asyncio
    async def test_get_issue_details_success(self, jira_client, mock_jira_response):
        """Test successful issue details retrieval."""
        # Mock the _make_request method
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_response = MagicMock(spec=httpx.Response)
            mock_response.json.return_value = mock_jira_response
            mock_request.return_value = mock_response
            
            result = await jira_client.get_issue_details("PROJ-123")
            
            assert result["status"] == "success"
            assert result["issue"]["key"] == "PROJ-123"
            assert result["key"] == "PROJ-123"
    
    @pytest.mark.asyncio
    async def test_get_issue_details_error(self, jira_client):
        """Test issue details retrieval with error."""
        # Mock the _make_request method to raise an exception
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_request.side_effect = Exception("Network error")
            
            result = await jira_client.get_issue_details("PROJ-123")
            
            assert result["status"] == "error"
            assert "Network error" in result["message"]
            assert result["key"] == "PROJ-123"
    
    @pytest.mark.asyncio
    async def test_search_issues_success(self, jira_client, mock_jira_search_response):
        """Test successful issue search."""
        # Mock the _make_request method
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_response = MagicMock(spec=httpx.Response)
            mock_response.json.return_value = mock_jira_search_response
            mock_request.return_value = mock_response
            
            result = await jira_client.search_issues("project = PROJ")
            
            assert result["status"] == "success"
            assert result["query"] == "project = PROJ"
            assert result["total"] == 1
            assert result["returned"] == 1
    
    @pytest.mark.asyncio
    async def test_search_issues_with_parameters(self, jira_client, mock_jira_search_response):
        """Test issue search with custom parameters."""
        # Mock the _make_request method
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_response = MagicMock(spec=httpx.Response)
            mock_response.json.return_value = mock_jira_search_response
            mock_request.return_value = mock_response
            
            result = await jira_client.search_issues(
                "project = PROJ",
                start_at=10,
                max_results=25,
                fields=["summary", "status"]
            )
            
            assert result["status"] == "success"
            # Verify the request was made with correct parameters
            mock_request.assert_called_once()
            call_args = mock_request.call_args
            assert call_args[0][1] == "/rest/api/3/search"  # endpoint is second positional argument
            assert call_args[1]["json_data"]["startAt"] == 10
            assert call_args[1]["json_data"]["maxResults"] == 25
            assert call_args[1]["json_data"]["fields"] == ["summary", "status"]


class TestJiraClientCreateOperations:
    """Test Jira issue creation operations."""
    
    @pytest.mark.asyncio
    async def test_create_issue_success(self, jira_client, sample_issue_data):
        """Test successful issue creation."""
        # Mock the _make_request method
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_response = MagicMock(spec=httpx.Response)
            mock_response.json.return_value = {
                "id": "12345",
                "key": "PROJ-124",
                "self": "https://test.atlassian.net/rest/api/3/issue/12345"
            }
            mock_request.return_value = mock_response
            
            result = await jira_client.create_issue(sample_issue_data)
            
            assert result["status"] == "success"
            assert result["issue"]["key"] == "PROJ-124"
            assert result["key"] == "PROJ-124"
    
    @pytest.mark.asyncio
    async def test_create_issue_error(self, jira_client, sample_issue_data):
        """Test issue creation with error."""
        # Mock the _make_request method to raise an exception
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_request.side_effect = Exception("Validation error")
            
            result = await jira_client.create_issue(sample_issue_data)
            
            assert result["status"] == "error"
            assert "Validation error" in result["message"]
            assert result["provided_data"] == sample_issue_data


class TestJiraClientCommentOperations:
    """Test Jira comment operations."""
    
    @pytest.mark.asyncio
    async def test_add_comment_success(self, jira_client):
        """Test successful comment addition."""
        # Mock the _make_request method
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_response = MagicMock(spec=httpx.Response)
            mock_response.json.return_value = {
                "id": "10001",
                "body": "Test comment text",
                "created": "2024-01-01T10:00:00.000+0000"
            }
            mock_request.return_value = mock_response
            
            result = await jira_client.add_comment("PROJ-123", "Test comment text")
            
            assert result["status"] == "success"
            assert result["comment"]["body"] == "Test comment text"
            assert result["key"] == "PROJ-123"
    
    @pytest.mark.asyncio
    async def test_add_comment_error(self, jira_client):
        """Test comment addition with error."""
        # Mock the _make_request method to raise an exception
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_request.side_effect = Exception("Permission denied")
            
            result = await jira_client.add_comment("PROJ-123", "Test comment")
            
            assert result["status"] == "error"
            assert "Permission denied" in result["message"]
            assert result["key"] == "PROJ-123"


class TestJiraClientTransitionOperations:
    """Test Jira transition operations."""
    
    @pytest.mark.asyncio
    async def test_get_issue_transitions_success(self, jira_client, sample_transition_data):
        """Test successful transition retrieval."""
        # Mock the _make_request method
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_response = MagicMock(spec=httpx.Response)
            mock_response.json.return_value = sample_transition_data
            mock_request.return_value = mock_response
            
            result = await jira_client.get_issue_transitions("PROJ-123")
            
            assert result["status"] == "success"
            assert result["transitions"]["transitions"][0]["name"] == "To Do"
            assert result["key"] == "PROJ-123"
    
    @pytest.mark.asyncio
    async def test_get_issue_transitions_error(self, jira_client):
        """Test transition retrieval with error."""
        # Mock the _make_request method to raise an exception
        with patch.object(jira_client, '_make_request') as mock_request:
            mock_request.side_effect = Exception("Issue not found")
            
            result = await jira_client.get_issue_transitions("PROJ-123")
            
            assert result["status"] == "error"
            assert "Issue not found" in result["message"]
            assert result["key"] == "PROJ-123"
