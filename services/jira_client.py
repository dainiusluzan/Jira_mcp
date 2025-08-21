"""
Jira API Client Service

This module provides a robust HTTP client for interacting with Jira's REST API
using httpx for async operations, with comprehensive error handling and retry logic.
"""

import asyncio
import base64
import logging
from typing import Any, Dict, List, Optional, Union
import httpx
from config.settings import get_settings
from models.jira_models import (
    JiraIssue,
    JiraIssueResponse,
    JiraSearchRequest,
    JiraSearchResponse,
    JiraErrorResponse,
    JiraAuthenticationError,
    JiraAuthorizationError,
    JiraNotFoundError,
    JiraRateLimitError,
    JiraValidationError,
    JiraServerError,
)
from utils.jira_error_mapper import (
    handle_httpx_exception,
    is_retryable_error,
    get_retry_delay,
    parse_jira_error_response,
)

logger = logging.getLogger(__name__)


class JiraClient:
    """
    Asynchronous Jira API client using httpx.
    
    This client handles authentication, rate limiting, error handling,
    and provides a clean interface for Jira operations.
    """
    
    def __init__(self):
        """Initialize the Jira client with configuration."""
        self.settings = get_settings()
        self._client: Optional[httpx.AsyncClient] = None
        self._auth_header = self._create_auth_header()
        
    def _create_auth_header(self) -> str:
        """
        Create the Basic Auth header for Jira API authentication.
        
        Returns:
            Base64 encoded authorization header value
        """
        credentials = f"{self.settings.jira_email}:{self.settings.jira_api_token}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        return f"Basic {encoded_credentials}"
    
    async def _get_client(self) -> httpx.AsyncClient:
        """
        Get or create the httpx async client.
        
        Returns:
            Configured httpx.AsyncClient instance
        """
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=str(self.settings.jira_base_url),
                timeout=httpx.Timeout(self.settings.http_timeout),
                headers={
                    "Authorization": self._auth_header,
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "User-Agent": f"JiraMCPServer/{self.settings.mcp_server_name}",
                },
                limits=httpx.Limits(
                    max_keepalive_connections=5,
                    max_connections=10,
                )
            )
        return self._client
    
    async def close(self):
        """Close the HTTP client and clean up resources."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        max_retries: Optional[int] = None,
    ) -> httpx.Response:
        """
        Make an HTTP request to Jira API with retry logic.
        
        Args:
            method: HTTP method (GET, POST, PUT, etc.)
            endpoint: API endpoint (e.g., "/rest/api/3/issue/PROJ-123")
            params: URL parameters
            json_data: JSON body data
            max_retries: Maximum retry attempts (defaults to config value)
            
        Returns:
            httpx.Response object
            
        Raises:
            Various Jira exceptions based on response status codes
        """
        if max_retries is None:
            max_retries = self.settings.http_max_retries
        
        client = await self._get_client()
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                logger.debug(f"Making {method} request to {endpoint} (attempt {attempt + 1})")
                
                response = await client.request(
                    method=method,
                    url=endpoint,
                    params=params,
                    json=json_data,
                )
                
                # Check for HTTP errors
                if response.status_code >= 400:
                    if is_retryable_error(response.status_code) and attempt < max_retries:
                        delay = get_retry_delay(response.status_code, attempt + 1)
                        logger.warning(
                            f"Request failed with status {response.status_code}, "
                            f"retrying in {delay}s (attempt {attempt + 1}/{max_retries})"
                        )
                        await asyncio.sleep(delay)
                        continue
                    else:
                        # Handle non-retryable errors or max retries exceeded
                        handle_httpx_exception(httpx.HTTPStatusError(
                            f"HTTP {response.status_code}",
                            request=response.request,
                            response=response
                        ))
                
                logger.debug(f"Request successful: {method} {endpoint} -> {response.status_code}")
                return response
                
            except httpx.RequestError as e:
                last_exception = e
                if attempt < max_retries:
                    delay = get_retry_delay(500, attempt + 1)  # Treat network errors like server errors
                    logger.warning(
                        f"Network error occurred, retrying in {delay}s "
                        f"(attempt {attempt + 1}/{max_retries}): {str(e)}"
                    )
                    await asyncio.sleep(delay)
                    continue
                else:
                    logger.error(f"Max retries exceeded for {method} {endpoint}: {str(e)}")
                    raise JiraServerError(f"Network error after {max_retries} retries: {str(e)}")
            
            except httpx.HTTPStatusError as e:
                handle_httpx_exception(e)
        
        # If we get here, all retries failed
        if last_exception:
            raise JiraServerError(f"Request failed after {max_retries} retries: {str(last_exception)}")
    
    async def get_issue_details(self, issue_key: str) -> Dict[str, Any]:
        """
        Get detailed information about a Jira issue.
        
        Args:
            issue_key: Jira issue key (e.g., "PROJ-123")
            
        Returns:
            Dictionary containing issue details
            
        Raises:
            JiraNotFoundError: If the issue doesn't exist
            JiraAuthenticationError: If authentication fails
            JiraAuthorizationError: If access is forbidden
            JiraServerError: For server errors
        """
        try:
            logger.info(f"Fetching issue details for: {issue_key}")
            
            endpoint = f"/rest/api/3/issue/{issue_key}"
            response = await self._make_request("GET", endpoint)
            
            issue_data = response.json()
            logger.debug(f"Successfully retrieved issue {issue_key}")
            
            return {
                "status": "success",
                "issue": issue_data,
                "key": issue_key,
            }
            
        except Exception as e:
            logger.error(f"Failed to get issue details for {issue_key}: {str(e)}")
            return {
                "status": "error",
                "message": str(e),
                "key": issue_key,
            }
    
    async def search_issues(
        self,
        jql_query: str,
        start_at: int = 0,
        max_results: int = 50,
        fields: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Search for Jira issues using JQL.
        
        Args:
            jql_query: JQL search query string
            start_at: Starting index for pagination
            max_results: Maximum number of results to return
            fields: Specific fields to include in response
            
        Returns:
            Dictionary containing search results
            
        Raises:
            JiraValidationError: If the JQL query is invalid
            JiraAuthenticationError: If authentication fails
            JiraServerError: For server errors
        """
        try:
            logger.info(f"Searching issues with JQL: {jql_query}")
            
            search_data = {
                "jql": jql_query,
                "startAt": start_at,
                "maxResults": max_results,
            }
            
            if fields:
                search_data["fields"] = fields
            
            endpoint = "/rest/api/3/search"
            response = await self._make_request("POST", endpoint, json_data=search_data)
            
            search_results = response.json()
            logger.debug(f"Search completed: found {search_results.get('total', 0)} issues")
            
            return {
                "status": "success",
                "results": search_results,
                "query": jql_query,
                "total": search_results.get("total", 0),
                "returned": len(search_results.get("issues", [])),
            }
            
        except Exception as e:
            logger.error(f"Failed to search issues with JQL '{jql_query}': {str(e)}")
            return {
                "status": "error",
                "message": str(e),
                "query": jql_query,
            }
    
    async def create_issue(self, issue_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new Jira issue.
        
        Args:
            issue_data: Dictionary containing issue field data
            
        Returns:
            Dictionary containing created issue information
            
        Raises:
            JiraValidationError: If the issue data is invalid
            JiraAuthenticationError: If authentication fails
            JiraServerError: For server errors
        """
        try:
            logger.info("Creating new Jira issue")
            
            endpoint = "/rest/api/3/issue"
            response = await self._make_request("POST", endpoint, json_data=issue_data)
            
            created_issue = response.json()
            issue_key = created_issue.get("key")
            logger.info(f"Successfully created issue: {issue_key}")
            
            return {
                "status": "success",
                "issue": created_issue,
                "key": issue_key,
            }
            
        except Exception as e:
            logger.error(f"Failed to create issue: {str(e)}")
            return {
                "status": "error",
                "message": str(e),
                "provided_data": issue_data,
            }
    
    async def update_issue(
        self,
        issue_key: str,
        update_data: Dict[str, Any],
        notify_users: bool = True,
    ) -> Dict[str, Any]:
        """
        Update an existing Jira issue.
        
        Args:
            issue_key: Jira issue key to update
            update_data: Dictionary containing update operations
            notify_users: Whether to notify users of changes
            
        Returns:
            Dictionary containing update status
            
        Raises:
            JiraNotFoundError: If the issue doesn't exist
            JiraValidationError: If the update data is invalid
            JiraAuthenticationError: If authentication fails
            JiraServerError: For server errors
        """
        try:
            logger.info(f"Updating issue: {issue_key}")
            
            # Add notification parameter
            params = {"notifyUsers": str(notify_users).lower()}
            
            endpoint = f"/rest/api/3/issue/{issue_key}"
            response = await self._make_request("PUT", endpoint, params=params, json_data=update_data)
            
            logger.info(f"Successfully updated issue: {issue_key}")
            
            return {
                "status": "success",
                "message": f"Issue {issue_key} updated successfully",
                "key": issue_key,
            }
            
        except Exception as e:
            logger.error(f"Failed to update issue {issue_key}: {str(e)}")
            return {
                "status": "error",
                "message": str(e),
                "key": issue_key,
            }
    
    async def get_issue_transitions(self, issue_key: str) -> Dict[str, Any]:
        """
        Get available transitions for a Jira issue.
        
        Args:
            issue_key: Jira issue key
            
        Returns:
            Dictionary containing available transitions
        """
        try:
            logger.info(f"Getting transitions for issue: {issue_key}")
            
            endpoint = f"/rest/api/3/issue/{issue_key}/transitions"
            response = await self._make_request("GET", endpoint)
            
            transitions = response.json()
            logger.debug(f"Found {len(transitions.get('transitions', []))} transitions for {issue_key}")
            
            return {
                "status": "success",
                "transitions": transitions,
                "key": issue_key,
            }
            
        except Exception as e:
            logger.error(f"Failed to get transitions for {issue_key}: {str(e)}")
            return {
                "status": "error",
                "message": str(e),
                "key": issue_key,
            }
    
    async def add_comment(self, issue_key: str, comment_body: str) -> Dict[str, Any]:
        """
        Add a comment to a Jira issue.
        
        Args:
            issue_key: Jira issue key
            comment_body: Comment text content
            
        Returns:
            Dictionary containing comment creation status
        """
        try:
            logger.info(f"Adding comment to issue: {issue_key}")
            
            comment_data = {
                "body": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {
                                    "type": "text",
                                    "text": comment_body
                                }
                            ]
                        }
                    ]
                }
            }
            
            endpoint = f"/rest/api/3/issue/{issue_key}/comment"
            response = await self._make_request("POST", endpoint, json_data=comment_data)
            
            comment = response.json()
            logger.info(f"Successfully added comment to {issue_key}")
            
            return {
                "status": "success",
                "comment": comment,
                "key": issue_key,
            }
            
        except Exception as e:
            logger.error(f"Failed to add comment to {issue_key}: {str(e)}")
            return {
                "status": "error",
                "message": str(e),
                "key": issue_key,
            }


# Global client instance
_jira_client_instance: Optional[JiraClient] = None


async def get_jira_client() -> JiraClient:
    """
    Get the global Jira client instance.
    
    Returns:
        JiraClient instance
    """
    global _jira_client_instance
    if _jira_client_instance is None:
        _jira_client_instance = JiraClient()
    return _jira_client_instance


async def close_jira_client():
    """Close the global Jira client and clean up resources."""
    global _jira_client_instance
    if _jira_client_instance:
        await _jira_client_instance.close()
        _jira_client_instance = None
