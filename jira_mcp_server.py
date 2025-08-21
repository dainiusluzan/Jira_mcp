"""
Jira MCP Server - Main Application Entry Point

This module implements a Model Context Protocol (MCP) server that exposes
Jira functionality as tools for AI models.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from mcp.server import FastMCP
from mcp.server.models import InitializationOptions

from config.settings import get_settings
from services.jira_client import JiraClient
from utils.logging_config import setup_structured_logging

# Configure logging
setup_structured_logging()
logger = logging.getLogger(__name__)

# Global Jira client instance
_jira_client: Optional[JiraClient] = None

# Create FastAPI app with lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    # Startup
    try:
        settings = get_settings()
        logger.info(f"Starting Jira MCP Server: {settings.mcp_server_name}")
        logger.info(f"Jira Base URL: {settings.jira_base_url}")
        yield
    finally:
        # Shutdown
        logger.info("Shutting down Jira MCP Server")
        await close_jira_client()

app = FastAPI(
    title="Jira MCP Server",
    description="Model Context Protocol server for Jira integration",
    version="1.0.0",
    lifespan=lifespan
)

# Create MCP server (exposed for MCP CLI)
server = FastMCP(
    "jira-mcp-server",
    "A Model Context Protocol server that provides Jira integration tools for AI models. This server allows AI assistants to interact with Jira instances to retrieve ticket information, search issues, create tickets, add comments, and manage workflows.",
    host="0.0.0.0",
    port=8000,
    stateless_http=True,
    json_response=True
)
mcp_server = server  # Keep alias for backward compatibility

# Mount MCP server to FastAPI app
app.mount("/mcp", server.streamable_http_app())

# Health check endpoint
class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: str

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for monitoring."""
    import datetime
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.datetime.utcnow().isoformat()
    )

# MCP Tool: Get Ticket Details
@mcp_server.tool()
async def get_ticket_details(ticket_key: str) -> Dict[str, Any]:
    """
    Get detailed information about a Jira ticket.
    
    Args:
        ticket_key: The Jira ticket key (e.g., PROJ-123)
        
    Returns:
        Dictionary containing ticket details or error information
    """
    try:
        logger.info(f"Requested ticket details for: {ticket_key}")
        
        # Get Jira client and fetch issue details
        jira_client = await get_jira_client()
        result = await jira_client.get_issue_details(ticket_key)
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting ticket details for {ticket_key}: {str(e)}")
        return {
            "status": "error",
            "message": f"Failed to get ticket details: {str(e)}",
            "ticket_key": ticket_key
        }

# MCP Tool: Search Tickets
@mcp_server.tool()
async def search_tickets(jql_query: str, max_results: int = 50) -> Dict[str, Any]:
    """
    Search for Jira tickets using JQL (Jira Query Language).
    
    Args:
        jql_query: JQL search query string
        max_results: Maximum number of results to return (default: 50)
        
    Returns:
        Dictionary containing search results or error information
    """
    try:
        logger.info(f"Searching tickets with JQL: {jql_query}")
        
        # Get Jira client and perform search
        jira_client = await get_jira_client()
        result = await jira_client.search_issues(jql_query, max_results=max_results)
        
        return result
        
    except Exception as e:
        logger.error(f"Error searching tickets with JQL '{jql_query}': {str(e)}")
        return {
            "status": "error",
            "message": f"Failed to search tickets: {str(e)}",
            "jql_query": jql_query
        }

# MCP Tool: Create Ticket
@mcp_server.tool()
async def create_ticket(
    project_key: str,
    summary: str,
    description: str,
    issue_type: str = "Task",
    priority: str = "Medium"
) -> Dict[str, Any]:
    """
    Create a new Jira ticket.
    
    Args:
        project_key: Project key (e.g., "PROJ")
        summary: Brief summary of the issue
        description: Detailed description of the issue
        issue_type: Type of issue (Task, Bug, Story, etc.)
        priority: Priority level (Low, Medium, High, etc.)
        
    Returns:
        Dictionary containing created ticket information
    """
    try:
        logger.info(f"Creating ticket in project: {project_key}")
        
        # Prepare issue data
        issue_data = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": description
                                }
                            ]
                        }
                    ]
                },
                "issuetype": {"name": issue_type},
                "priority": {"name": priority}
            }
        }
        
        # Get Jira client and create issue
        jira_client = await get_jira_client()
        result = await jira_client.create_issue(issue_data)
        
        return result
        
    except Exception as e:
        logger.error(f"Error creating ticket: {str(e)}")
        return {
            "status": "error",
            "message": f"Failed to create ticket: {str(e)}",
            "project_key": project_key
        }

# MCP Tool: Add Comment
@mcp_server.tool()
async def add_comment(ticket_key: str, comment_body: str) -> Dict[str, Any]:
    """
    Add a comment to a Jira ticket.
    
    Args:
        ticket_key: The Jira ticket key (e.g., PROJ-123)
        comment_body: The comment text to add
        
    Returns:
        Dictionary containing comment addition status
    """
    try:
        logger.info(f"Adding comment to ticket: {ticket_key}")
        
        # Get Jira client and add comment
        jira_client = await get_jira_client()
        result = await jira_client.add_comment(ticket_key, comment_body)
        
        return result
        
    except Exception as e:
        logger.error(f"Error adding comment to {ticket_key}: {str(e)}")
        return {
            "status": "error",
            "message": f"Failed to add comment: {str(e)}",
            "ticket_key": ticket_key
        }

# MCP Tool: Get Transitions
@mcp_server.tool()
async def get_ticket_transitions(ticket_key: str) -> Dict[str, Any]:
    """
    Get available status transitions for a Jira ticket.
    
    Args:
        ticket_key: The Jira ticket key (e.g., PROJ-123)
        
    Returns:
        Dictionary containing available transitions
    """
    try:
        logger.info(f"Getting transitions for ticket: {ticket_key}")
        
        # Get Jira client and fetch transitions
        jira_client = await get_jira_client()
        result = await jira_client.get_issue_transitions(ticket_key)
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting transitions for {ticket_key}: {str(e)}")
        return {
            "status": "error",
            "message": f"Failed to get transitions: {str(e)}",
            "ticket_key": ticket_key
        }

if __name__ == "__main__":
    # Development server
    try:
        settings = get_settings()
        uvicorn.run(
            "jira_mcp_server:app",
            host=settings.server_host,
            port=settings.server_port,
            reload=True,
            log_level="info"
        )
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        exit(1)
