# MCP Client Integration Guide

## 🚀 **Complete Guide to Integrating Jira MCP Server with Your Applications**

This guide provides comprehensive instructions for integrating the Jira MCP Server with various MCP clients, AI assistants, and custom applications.

## 📋 **Table of Contents**

1. [What is MCP?](#what-is-mcp)
2. [Quick Start](#quick-start)
3. [Client Configuration Examples](#client-configuration-examples)
4. [Available Tools Reference](#available-tools-reference)
5. [Error Handling](#error-handling)
6. [Testing Your Integration](#testing-your-integration)
7. [Troubleshooting](#troubleshooting)
8. [Advanced Usage](#advanced-usage)

## 🔍 **What is MCP?**

The **Model Context Protocol (MCP)** is an open standard that enables AI models and applications to communicate with external tools and data sources. Think of it as a "plugin system" for AI assistants.

**Key Benefits:**
- **AI Integration**: Connect AI tools directly to Jira
- **Real-time Data**: Access live Jira information
- **Automated Workflows**: AI can create, update, and manage tickets
- **Standard Protocol**: Works with any MCP-compliant client

## ⚡ **Quick Start**

### 1. **Start the Jira MCP Server**

```bash
# Clone and setup
git clone <repository-url>
cd Jira_mcp

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp env.example .env
# Edit .env with your Jira credentials

# Start the server
python jira_mcp_server.py
```

### 2. **Test Basic Connectivity**

```bash
# Health check (uses SERVER_PORT from .env, default 8000)
curl http://localhost:${SERVER_PORT:-8000}/health

# Expected response:
# {"status":"healthy","service":"Ticket Validation Service"}
```

### 3. **Connect Your MCP Client**

The server will output connection details when it starts. Most clients connect via TCP or Unix sockets.

## 🔧 **Client Configuration Examples**

### **Claude Desktop**

Create or edit `~/.config/claude-desktop/mcp-servers.json`:

```json
{
  "mcpServers": {
    "jira": {
      "command": "python",
      "args": ["/path/to/Jira_mcp/jira_mcp_server.py"],
      "env": {
        "JIRA_BASE_URL": "https://your-company.atlassian.net",
        "JIRA_EMAIL": "your-email@company.com",
        "JIRA_API_TOKEN": "your-api-token"
      }
    }
  }
}
```

### **Ollama**

Create or edit `~/.ollama/mcp-servers.json`:

```json
{
  "mcpServers": {
    "jira": {
      "command": "python",
      "args": ["/path/to/Jira_mcp/jira_mcp_server.py"],
      "env": {
        "JIRA_BASE_URL": "https://your-company.atlassian.net",
        "JIRA_EMAIL": "your-email@company.com",
        "JIRA_API_TOKEN": "your-api-token"
      }
    }
  }
}
```

### **Custom Python Application**

```python
import asyncio
from mcp import ClientSession, StdioServerParameters

async def connect_to_jira_mcp():
    # Configure the server
    server_params = StdioServerParameters(
        command="python",
        args=["/path/to/Jira_mcp/jira_mcp_server.py"],
        env={
            "JIRA_BASE_URL": "https://your-company.atlassian.net",
            "JIRA_EMAIL": "your-email@company.com",
            "JIRA_API_TOKEN": "your-api-token"
        }
    )
    
    # Connect to the server
    async with ClientSession(server_params) as session:
        # List available tools
        tools = await session.list_tools()
        print(f"Available tools: {[tool.name for tool in tools.tools]}")
        
        # Use a tool
        result = await session.call_tool("get_ticket_details", {
            "ticket_key": "PROJ-123"
        })
        
        print(f"Result: {result}")
```

### **Docker Deployment**

```bash
# Build and run with Docker
make deploy

# Or manually
docker build -t jira-mcp-server .
docker run -p 8000:8000 --env-file .env jira-mcp-server
```

## 🛠️ **Available Tools Reference**

### **1. get_ticket_details**

Retrieve detailed information about a specific Jira ticket.

**Parameters:**
- `ticket_key` (string, required): Jira ticket key (e.g., "PROJ-123")

**Example Usage:**
```python
result = await client.call_tool("get_ticket_details", {
    "ticket_key": "PROJ-123"
})

# Success response
if result["status"] == "success":
    ticket = result["issue"]
    print(f"Ticket: {ticket['key']}")
    print(f"Summary: {ticket['summary']}")
    print(f"Status: {ticket['status']['name']}")
    print(f"Priority: {ticket['priority']['name']}")
```

**Response Structure:**
```json
{
  "status": "success",
  "issue": {
    "key": "PROJ-123",
    "summary": "Fix login bug",
    "description": "Users cannot log in...",
    "status": {"name": "In Progress"},
    "priority": {"name": "High"},
    "assignee": {"displayName": "John Doe"},
    "created": "2024-01-15T10:00:00Z"
  },
  "key": "PROJ-123"
}
```

### **2. search_tickets**

Search for Jira tickets using JQL (Jira Query Language).

**Parameters:**
- `jql_query` (string, required): JQL search query
- `max_results` (integer, optional): Maximum results to return (default: 50)
- `start_at` (integer, optional): Starting position for pagination (default: 0)
- `fields` (array, optional): Specific fields to return

**Example Usage:**
```python
# Search for high priority bugs
result = await client.call_tool("search_tickets", {
    "jql_query": "priority = High AND type = Bug",
    "max_results": 25,
    "fields": ["summary", "status", "priority", "assignee"]
})

# Process results
if result["status"] == "success":
    for issue in result["issues"]:
        print(f"{issue['key']}: {issue['summary']} ({issue['status']['name']})")
```

**JQL Examples:**
```sql
-- High priority bugs
priority = High AND type = Bug

-- My assigned tickets
assignee = currentUser()

-- Recent tickets
created >= -7d

-- Complex query
project = PROJ AND status in ("In Progress", "Review") AND priority in (High, Critical)
```

### **3. create_ticket**

Create a new ticket in Jira.

**Parameters:**
- `project_key` (string, required): Jira project key
- `summary` (string, required): Ticket summary/title
- `description` (string, required): Detailed description
- `issue_type` (string, required): Type of issue (Bug, Task, Story, etc.)
- `priority` (string, optional): Priority level
- `assignee` (string, optional): Assignee username

**Example Usage:**
```python
result = await client.call_tool("create_ticket", {
    "project_key": "PROJ",
    "summary": "Critical bug in login system",
    "description": "Users cannot log in after password reset. Steps to reproduce:\n1. Reset password\n2. Try to log in\n3. Error occurs",
    "issue_type": "Bug",
    "priority": "High",
    "assignee": "john.doe"
})

if result["status"] == "success":
    new_ticket = result["issue"]
    print(f"Created ticket: {new_ticket['key']}")
```

### **4. add_comment**

Add a comment to an existing Jira ticket.

**Parameters:**
- `ticket_key` (string, required): Jira ticket key
- `comment_text` (string, required): Comment content

**Example Usage:**
```python
result = await client.call_tool("add_comment", {
    "ticket_key": "PROJ-123",
    "comment_text": "Investigation complete. Root cause identified as expired session tokens."
})

if result["status"] == "success":
    comment = result["comment"]
    print(f"Comment added: {comment['id']}")
```

### **5. get_ticket_transitions**

Get available status transitions for a ticket.

**Parameters:**
- `ticket_key` (string, required): Jira ticket key

**Example Usage:**
```python
result = await client.call_tool("get_ticket_transitions", {
    "ticket_key": "PROJ-123"
})

if result["status"] == "success":
    transitions = result["transitions"]
    print("Available transitions:")
    for transition in transitions:
        print(f"- {transition['name']} (ID: {transition['id']})")
```

## ⚠️ **Error Handling**

All MCP tools return structured responses with consistent error handling:

### **Success Response**
```json
{
  "status": "success",
  "data": {...},
  "key": "PROJ-123"
}
```

### **Error Response**
```json
{
  "status": "error",
  "message": "Ticket PROJ-999 not found",
  "error_type": "not_found",
  "key": "PROJ-999"
}
```

### **Common Error Types**
- `authentication_error`: Invalid credentials
- `authorization_error`: Insufficient permissions
- `not_found`: Resource not found
- `validation_error`: Invalid input data
- `rate_limit_error`: Too many requests
- `server_error`: Jira server issues

### **Error Handling Example**
```python
try:
    result = await client.call_tool("get_ticket_details", {
        "ticket_key": "INVALID-123"
    })
    
    if result["status"] == "success":
        # Process success
        process_ticket(result["issue"])
    else:
        # Handle error
        handle_error(result["error_type"], result["message"])
        
except Exception as e:
    # Handle unexpected errors
    print(f"Unexpected error: {e}")
```

## 🧪 **Testing Your Integration**

### **Using MCP Inspector**

The easiest way to test your integration:

```bash
# Install MCP Inspector
pip install mcp

# Test the server
mcp dev mcp run jira_mcp_server.py
```

This opens an interactive session where you can:
- List available tools
- Test tool calls with parameters
- See real-time responses
- Debug connection issues

### **Testing Individual Tools**

```bash
# Test health endpoint (uses SERVER_PORT from .env, default 8000)
curl http://localhost:${SERVER_PORT:-8000}/health

# Test with sample data
python -c "
import asyncio
from mcp import ClientSession, StdioServerParameters

async def test():
    server_params = StdioServerParameters(
        command='python',
        args=['jira_mcp_server.py']
    )
    
    async with ClientSession(server_params) as session:
        tools = await session.list_tools()
        print(f'Available tools: {[t.name for t in tools.tools]}')

asyncio.run(test())
"
```

## 🔧 **Troubleshooting**

### **Common Issues**

#### **1. Connection Refused**
```bash
# Check if server is running
ps aux | grep jira_mcp_server

# Check port availability
netstat -an | grep 8000

# Restart server
python jira_mcp_server.py
```

#### **2. Authentication Errors**
```bash
# Verify environment variables
echo $JIRA_BASE_URL
echo $JIRA_EMAIL
echo $JIRA_API_TOKEN

# Test Jira API directly
curl -u "email:token" "https://your-company.atlassian.net/rest/api/3/myself"
```

#### **3. Permission Errors**
- Ensure your Jira user has appropriate permissions
- Check project access for the project keys you're using
- Verify API token has necessary scopes

#### **4. Rate Limiting**
- Jira allows 1,000 requests per hour per user
- The server automatically retries with exponential backoff
- Consider implementing caching for frequently accessed data

### **Debug Mode**

Enable debug logging for troubleshooting:

```bash
# Set debug level
export LOG_LEVEL=DEBUG

# Start server
python jira_mcp_server.py
```

## 🚀 **Advanced Usage**

### **Batch Operations**

```python
# Process multiple tickets
ticket_keys = ["PROJ-123", "PROJ-124", "PROJ-125"]
results = []

for key in ticket_keys:
    result = await client.call_tool("get_ticket_details", {"ticket_key": key})
    results.append(result)

# Process results
successful_tickets = [r["issue"] for r in results if r["status"] == "success"]
failed_tickets = [r for r in results if r["status"] == "error"]
```

### **Error Recovery**

```python
async def get_ticket_with_retry(ticket_key, max_retries=3):
    for attempt in range(max_retries):
        try:
            result = await client.call_tool("get_ticket_details", {
                "ticket_key": ticket_key
            })
            
            if result["status"] == "success":
                return result["issue"]
            elif result["error_type"] == "rate_limit_error":
                # Wait and retry
                await asyncio.sleep(2 ** attempt)
                continue
            else:
                # Non-retryable error
                return None
                
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            await asyncio.sleep(1)
    
    return None
```

### **Custom Tool Wrappers**

```python
class JiraMCPClient:
    def __init__(self, session):
        self.session = session
    
    async def get_ticket_summary(self, ticket_key):
        """Get just the summary of a ticket"""
        result = await self.session.call_tool("get_ticket_details", {
            "ticket_key": ticket_key
        })
        
        if result["status"] == "success":
            return result["issue"]["summary"]
        return None
    
    async def search_my_bugs(self):
        """Search for bugs assigned to current user"""
        result = await self.session.call_tool("search_tickets", {
            "jql_query": "assignee = currentUser() AND type = Bug",
            "max_results": 50
        })
        
        if result["status"] == "success":
            return result["issues"]
        return []
```

## 📚 **Additional Resources**

- **MCP Protocol**: [Official Documentation](https://modelcontextprotocol.io/)
- **Jira REST API**: [Atlassian Documentation](https://developer.atlassian.com/cloud/jira/platform/rest/v3/)
- **JQL Reference**: [Jira Query Language Guide](https://support.atlassian.com/jira-software-cloud/docs/use-advanced-search-with-jql/)
- **Project Repository**: [GitHub Repository](<repository-url>)

## 🆘 **Getting Help**

If you encounter issues:

1. **Check the logs**: Enable debug logging
2. **Verify configuration**: Ensure all environment variables are set
3. **Test connectivity**: Use the health endpoint and MCP Inspector
4. **Review permissions**: Verify Jira user permissions and API token scope
5. **Check rate limits**: Ensure you're not exceeding Jira API limits

---

**Happy integrating! 🚀**

This guide should get you up and running with the Jira MCP Server in no time. The server is production-ready and designed to handle real-world usage scenarios.
