# Jira MCP Server

A Model Context Protocol (MCP) server that exposes Jira functionality as tools for AI models. This server allows AI assistants to interact with Jira instances to retrieve ticket information, search issues, and perform other Jira operations.

## Features

- **MCP Compliance**: Full Model Context Protocol implementation
- **Jira Integration**: Direct integration with Jira REST API v3
- **Async Operations**: Built with httpx for high-performance async HTTP operations
- **Production Ready**: Comprehensive error handling, logging, and monitoring
- **Type Safe**: Full Pydantic models for data validation
- **Health Monitoring**: Built-in health check endpoints

## Architecture

```
Jira MCP Server
├── MCP Protocol Layer (FastMCP)
├── FastAPI Web Framework
├── Jira Service Layer (httpx client)
├── Configuration Management (Pydantic Settings)
├── Error Handling & Utilities
└── Data Models (Pydantic)
```

## Prerequisites

- Python 3.12+
- Jira Cloud instance or self-hosted Jira
- Atlassian API token

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Jira_mcp
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

1. **Copy environment template**
   ```bash
   cp env.example .env
   ```

2. **Edit `.env` file with your Jira credentials**
   ```bash
   # Required
   JIRA_BASE_URL=https://your-company.atlassian.net
   JIRA_EMAIL=your-email@company.com
   JIRA_API_TOKEN=your-api-token-here
   
   # Optional (defaults provided)
SERVER_HOST=0.0.0.0
SERVER_PORT=8002  # Change this to any port you want
LOG_LEVEL=INFO
   ```

3. **Generate API Token**
   - Go to [Atlassian Account Settings](https://id.atlassian.com/manage-profile/security/api-tokens)
   - Click "Create API token"
   - Give it a label (e.g., "Jira MCP Server")
   - Copy the token and paste it in your `.env` file

## Usage

### Development Mode

```bash
# Run the development server
python jira_mcp_server.py
```

The server will start on `http://localhost:8000` with auto-reload enabled.

### Production Mode

```bash
# Run with MCP protocol
mcp run jira_mcp_server.py
```

### Health Check

```bash
curl http://localhost:${SERVER_PORT:-8000}/health
```

## MCP Client Integration

### What is MCP?

The **Model Context Protocol (MCP)** is a standard that allows AI models and applications to communicate with external tools and data sources. This Jira MCP Server exposes Jira functionality as "tools" that AI assistants can use.

### Connecting Your MCP Client

#### 1. **Start the MCP Server**

First, ensure your Jira MCP Server is running:

```bash
# Development mode
python jira_mcp_server.py

# Production mode
mcp run jira_mcp_server.py
```

#### 2. **Configure Your MCP Client**

Most MCP clients connect via TCP or Unix sockets. The server will output connection details when it starts.

**Example client configuration:**
```json
{
  "mcpServers": {
    "jira": {
      "command": "mcp",
      "args": ["run", "jira_mcp_server.py"],
      "env": {
        "JIRA_BASE_URL": "https://your-company.atlassian.net",
        "JIRA_EMAIL": "your-email@company.com",
        "JIRA_API_TOKEN": "your-api-token"
      }
    }
  }
}
```

#### 3. **Available MCP Tools**

Once connected, your MCP client will have access to these Jira tools:

- **`get_ticket_details`**: Retrieve detailed information about a specific ticket
- **`search_tickets`**: Search for tickets using JQL queries
- **`create_ticket`**: Create new tickets in Jira
- **`add_comment`**: Add comments to existing tickets
- **`get_ticket_transitions`**: Get available status transitions for a ticket

#### 4. **Using the Tools in Your AI Application**

**Example: Get Ticket Details**
```python
# In your MCP client application
result = await client.call_tool("get_ticket_details", {
    "ticket_key": "PROJ-123"
})

# Result will contain ticket information
ticket = result["issue"]
print(f"Ticket: {ticket['key']} - {ticket['summary']}")
```

**Example: Search Tickets**
```python
# Search for high priority bugs
result = await client.call_tool("search_tickets", {
    "jql_query": "priority = High AND type = Bug",
    "max_results": 25
})

# Process search results
for issue in result["issues"]:
    print(f"{issue['key']}: {issue['summary']}")
```

**Example: Create Ticket**
```python
# Create a new bug report
result = await client.call_tool("create_ticket", {
    "project_key": "PROJ",
    "summary": "Critical bug in login system",
    "description": "Users cannot log in after password reset",
    "issue_type": "Bug",
    "priority": "High"
})

# Get the created ticket key
new_ticket_key = result["issue"]["key"]
```

#### 5. **Error Handling**

The MCP tools return structured responses with error handling:

```python
# Check if the operation was successful
if result["status"] == "success":
    # Process successful result
    ticket_data = result["issue"]
else:
    # Handle error
    error_message = result["message"]
    error_type = result.get("error_type", "unknown")
    print(f"Error ({error_type}): {error_message}")
```

#### 6. **Popular MCP Clients**

This server is compatible with various MCP clients:

- **Claude Desktop**: Native MCP support
- **Ollama**: Local AI models with MCP
- **Custom Applications**: Any application implementing MCP protocol
- **AI Assistants**: ChatGPT, Claude, and other AI tools with MCP support

#### 7. **Testing the Connection**

You can test your MCP connection using the MCP Inspector:

```bash
# Install MCP Inspector
pip install mcp

# Test the connection
mcp dev mcp run jira_mcp_server.py
```

This will open an interactive session where you can test all the available tools.

### Docker Deployment

If you're using Docker, the server can be deployed as a container:

```bash
# Build and run
make deploy

# Or manually
docker build -t jira-mcp-server .
docker run -p 8000:8000 --env-file .env jira-mcp-server
```

Response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2024-01-01T12:00:00"
}
```

## MCP Tools

### get_ticket_details

Retrieve detailed information about a Jira ticket.

**Parameters:**
- `ticket_key` (string): Jira ticket key (e.g., "PROJ-123")

**Example:**
```python
# In your MCP client
result = await client.call_tool("get_ticket_details", {"ticket_key": "PROJ-123"})
```

### search_tickets

Search for Jira tickets using JQL (Jira Query Language).

**Parameters:**
- `jql_query` (string): JQL search query
- `max_results` (integer, optional): Maximum results to return (default: 50)

**Example:**
```python
# Search for high priority bugs
result = await client.call_tool("search_tickets", {
    "jql_query": "priority = High AND type = Bug",
    "max_results": 25
})
```

## Development

### Project Structure

```
Jira_mcp/
├── config/                 # Configuration management
│   ├── __init__.py
│   └── settings.py
├── models/                 # Pydantic data models
│   ├── __init__.py
│   └── jira_models.py
├── services/               # Business logic services
├── utils/                  # Utility functions
│   ├── __init__.py
│   └── jira_error_mapper.py
├── tests/                  # Test suite
├── jira_mcp_server.py      # Main application
├── requirements.txt         # Dependencies
├── env.example             # Environment template
└── README.md               # This file
```

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-httpx

# Run tests
pytest tests/
```

### Code Quality

```bash
# Install development dependencies
pip install black isort mypy

# Format code
black .
isort .

# Type checking
mypy .
```

## API Reference

### Jira REST API Endpoints

- **Get Issue**: `GET /rest/api/3/issue/{issueKeyOrId}`
- **Search Issues**: `POST /rest/api/3/search`
- **Create Issue**: `POST /rest/api/3/issue`
- **Update Issue**: `PUT /rest/api/3/issue/{issueKeyOrId}`

### Rate Limits

- **Standard**: 1,000 requests per hour per user
- **Burst**: Up to 10 requests per second
- **Handling**: Automatic retry with exponential backoff

## Error Handling

The server provides comprehensive error handling with specific exception types:

- `JiraAuthenticationError`: Invalid credentials (401)
- `JiraAuthorizationError`: Insufficient permissions (403)
- `JiraNotFoundError`: Resource not found (404)
- `JiraRateLimitError`: Rate limit exceeded (429)
- `JiraValidationError`: Invalid request data (400)
- `JiraServerError`: Jira server errors (5xx)

## Monitoring

### Health Endpoints

- `/health`: Basic health status
- `/metrics`: Prometheus metrics (planned)
- `/docs`: API documentation (FastAPI auto-generated)

### Logging

Structured logging with configurable levels:
- `DEBUG`: Detailed debugging information
- `INFO`: General operational information
- `WARNING`: Warning messages
- `ERROR`: Error conditions
- `CRITICAL`: Critical errors

## Security

- **Authentication**: API token-based authentication
- **HTTPS**: Enforced for production deployments
- **Input Validation**: All inputs validated with Pydantic
- **Error Sanitization**: Sensitive information not exposed in errors

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Ensure code quality checks pass
6. Submit a pull request

## License

[Add your license information here]

## Support

For issues and questions:
1. Check the documentation
2. Search existing issues
3. Create a new issue with detailed information

## Roadmap

- [ ] Additional Jira tools (create, update, comment)
- [ ] Advanced search capabilities
- [ ] Webhook support
- [ ] Metrics and monitoring
- [ ] Docker containerization
- [ ] Kubernetes deployment
