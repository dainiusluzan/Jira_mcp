"""
Integration tests for MCP server and tool functionality.
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from jira_mcp_server import app, mcp_server


@pytest.fixture
def test_client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest_asyncio.fixture
async def mock_jira_client():
    """Create a mock Jira client for testing."""
    mock_client = AsyncMock()
    
    # Mock successful responses
    mock_client.get_issue_details.return_value = {
        "status": "success",
        "issue": {
            "key": "PROJ-123",
            "summary": "Test Issue",
            "status": "To Do"
        },
        "key": "PROJ-123"
    }
    
    mock_client.search_issues.return_value = {
        "status": "success",
        "results": {
            "total": 1,
            "issues": [{"key": "PROJ-123", "summary": "Test Issue"}]
        },
        "query": "project = PROJ",
        "total": 1,
        "returned": 1
    }
    
    mock_client.create_issue.return_value = {
        "status": "success",
        "issue": {"key": "PROJ-124"},
        "key": "PROJ-124"
    }
    
    mock_client.add_comment.return_value = {
        "status": "success",
        "comment": {"id": "10001", "body": "Test comment"},
        "key": "PROJ-123"
    }
    
    mock_client.get_issue_transitions.return_value = {
        "status": "success",
        "transitions": {
            "transitions": [
                {"id": "1", "name": "To Do"},
                {"id": "2", "name": "In Progress"}
            ]
        },
        "key": "PROJ-123"
    }
    
    return mock_client


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_endpoint(self, test_client):
        """Test that health endpoint returns correct response."""
        response = test_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"
        assert "timestamp" in data


class TestMCPTools:
    """Test MCP tool functionality."""
    
    @pytest.mark.asyncio
    async def test_get_ticket_details_success(self, mock_jira_client):
        """Test successful ticket details retrieval."""
        from jira_mcp_server import get_ticket_details
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await get_ticket_details("PROJ-123")
            
            assert result["status"] == "success"
            assert result["issue"]["key"] == "PROJ-123"
            assert result["key"] == "PROJ-123"
            
            # Verify the service was called
            mock_jira_client.get_issue_details.assert_called_once_with("PROJ-123")
    
    @pytest.mark.asyncio
    async def test_get_ticket_details_error(self, mock_jira_client):
        """Test ticket details retrieval with error."""
        from jira_mcp_server import get_ticket_details
        
        # Mock the service to raise an exception
        mock_jira_client.get_issue_details.side_effect = Exception("Service error")
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await get_ticket_details("PROJ-123")
            
            assert result["status"] == "error"
            assert "Service error" in result["message"]
            assert result["ticket_key"] == "PROJ-123"
    
    @pytest.mark.asyncio
    async def test_search_tickets_success(self, mock_jira_client):
        """Test successful ticket search."""
        from jira_mcp_server import search_tickets
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await search_tickets("project = PROJ", max_results=25)
            
            assert result["status"] == "success"
            assert result["query"] == "project = PROJ"
            assert result["total"] == 1
            assert result["returned"] == 1
            
            # Verify the service was called with correct parameters
            mock_jira_client.search_issues.assert_called_once_with(
                "project = PROJ",
                max_results=25
            )
    
    @pytest.mark.asyncio
    async def test_search_tickets_error(self, mock_jira_client):
        """Test ticket search with error."""
        from jira_mcp_server import search_tickets
        
        # Mock the service to raise an exception
        mock_jira_client.search_issues.side_effect = Exception("Search error")
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await search_tickets("project = PROJ")
            
            assert result["status"] == "error"
            assert "Search error" in result["message"]
            assert result["jql_query"] == "project = PROJ"
    
    @pytest.mark.asyncio
    async def test_create_ticket_success(self, mock_jira_client):
        """Test successful ticket creation."""
        from jira_mcp_server import create_ticket
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await create_ticket(
                project_key="PROJ",
                summary="Test Issue",
                description="Test description",
                issue_type="Task",
                priority="Medium"
            )
            
            assert result["status"] == "success"
            assert result["issue"]["key"] == "PROJ-124"
            assert result["key"] == "PROJ-124"
            
            # Verify the service was called
            mock_jira_client.create_issue.assert_called_once()
            call_args = mock_jira_client.create_issue.call_args[0][0]
            assert call_args["fields"]["project"]["key"] == "PROJ"
            assert call_args["fields"]["summary"] == "Test Issue"
            assert call_args["fields"]["issuetype"]["name"] == "Task"
            assert call_args["fields"]["priority"]["name"] == "Medium"
    
    @pytest.mark.asyncio
    async def test_create_ticket_error(self, mock_jira_client):
        """Test ticket creation with error."""
        from jira_mcp_server import create_ticket
        
        # Mock the service to raise an exception
        mock_jira_client.create_issue.side_effect = Exception("Creation error")
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await create_ticket(
                project_key="PROJ",
                summary="Test Issue",
                description="Test description"
            )
            
            assert result["status"] == "error"
            assert "Creation error" in result["message"]
            assert result["project_key"] == "PROJ"
    
    @pytest.mark.asyncio
    async def test_add_comment_success(self, mock_jira_client):
        """Test successful comment addition."""
        from jira_mcp_server import add_comment
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await add_comment("PROJ-123", "Test comment text")
            
            assert result["status"] == "success"
            assert result["comment"]["body"] == "Test comment"
            assert result["key"] == "PROJ-123"
            
            # Verify the service was called
            mock_jira_client.add_comment.assert_called_once_with("PROJ-123", "Test comment text")
    
    @pytest.mark.asyncio
    async def test_add_comment_error(self, mock_jira_client):
        """Test comment addition with error."""
        from jira_mcp_server import add_comment
        
        # Mock the service to raise an exception
        mock_jira_client.add_comment.side_effect = Exception("Comment error")
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await add_comment("PROJ-123", "Test comment")
            
            assert result["status"] == "error"
            assert "Comment error" in result["message"]
            assert result["ticket_key"] == "PROJ-123"
    
    @pytest.mark.asyncio
    async def test_get_ticket_transitions_success(self, mock_jira_client):
        """Test successful transition retrieval."""
        from jira_mcp_server import get_ticket_transitions
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await get_ticket_transitions("PROJ-123")
            
            assert result["status"] == "success"
            assert len(result["transitions"]["transitions"]) == 2
            assert result["key"] == "PROJ-123"
            
            # Verify the service was called
            mock_jira_client.get_issue_transitions.assert_called_once_with("PROJ-123")
    
    @pytest.mark.asyncio
    async def test_get_ticket_transitions_error(self, mock_jira_client):
        """Test transition retrieval with error."""
        from jira_mcp_server import get_ticket_transitions
        
        # Mock the service to raise an exception
        mock_jira_client.get_issue_transitions.side_effect = Exception("Transition error")
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await get_ticket_transitions("PROJ-123")
            
            assert result["status"] == "error"
            assert "Transition error" in result["message"]
            assert result["ticket_key"] == "PROJ-123"


class TestMCPServerConfiguration:
    """Test MCP server configuration and setup."""
    
    def test_mcp_server_creation(self):
        """Test that MCP server is properly configured."""
        assert mcp_server is not None
        assert hasattr(mcp_server, 'tool')
        assert callable(mcp_server.tool)
    
    def test_fastapi_app_configuration(self):
        """Test that FastAPI app is properly configured."""
        assert app is not None
        assert app.title == "Jira MCP Server"
        assert app.description == "Model Context Protocol server for Jira integration"
        assert app.version == "1.0.0"
    
    def test_health_endpoint_registration(self):
        """Test that health endpoint is registered."""
        routes = [route.path for route in app.routes]
        assert "/health" in routes
        
        # Check that it's a GET endpoint
        health_route = next(route for route in app.routes if route.path == "/health")
        assert "GET" in [method for method in health_route.methods]


class TestErrorHandling:
    """Test error handling in MCP tools."""
    
    @pytest.mark.asyncio
    async def test_tool_exception_handling(self, mock_jira_client):
        """Test that tool exceptions are properly handled."""
        from jira_mcp_server import get_ticket_details
        
        # Mock the service to raise a specific exception
        mock_jira_client.get_issue_details.side_effect = ValueError("Invalid ticket key")
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await get_ticket_details("INVALID-123")
            
            # Should return error status, not raise exception
            assert result["status"] == "error"
            assert "Invalid ticket key" in result["message"]
            assert result["ticket_key"] == "INVALID-123"
    
    @pytest.mark.asyncio
    async def test_tool_logging_on_error(self, mock_jira_client, caplog):
        """Test that errors are properly logged."""
        from jira_mcp_server import get_ticket_details
        
        # Mock the service to raise an exception
        mock_jira_client.get_issue_details.side_effect = Exception("Test error")
        
        with patch('jira_mcp_server.get_jira_client', return_value=mock_jira_client):
            result = await get_ticket_details("PROJ-123")
            
            # Check that error was logged
            assert "Test error" in caplog.text
            assert "Error getting ticket details for PROJ-123" in caplog.text
