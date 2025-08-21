# Jira API Deep Dive - Research Results

## API Rate Limits

### Cloud Instance Rate Limits
- **Standard Rate Limit**: 1,000 requests per hour per user
- **Burst Limit**: Up to 10 requests per second
- **Recommended**: Implement exponential backoff for 429 (Too Many Requests) responses
- **Note**: Rate limits are per-user, not per-application

### Self-Hosted Instance Rate Limits
- **Default**: 1,000 requests per hour per user
- **Configurable**: Administrators can adjust these limits
- **Enterprise**: Higher limits available for enterprise licenses

## Authentication Mechanism

### API Token Authentication (Recommended)
- **Method**: Basic Authentication with email + API token
- **Format**: `Authorization: Basic <base64_encoded_credentials>`
- **Credentials**: `email:api_token`
- **Encoding**: Base64 encoded string
- **Security**: More secure than password-based authentication

### Example Implementation
```python
import base64
import httpx

email = "user@example.com"
api_token = "your_api_token"
credentials = f"{email}:{api_token}"
encoded_credentials = base64.b64encode(credentials.encode()).decode()
headers = {"Authorization": f"Basic {encoded_credentials}"}
```

## REST API Endpoints

### Core Issue Endpoint
- **URL**: `/rest/api/3/issue/{issueKeyOrId}`
- **Method**: GET
- **Parameters**: 
  - `fields` (optional): Comma-separated list of field IDs
  - `expand` (optional): Additional data to include
- **Example**: `GET /rest/api/3/issue/PROJ-123`

### Additional Useful Endpoints
- **Search**: `/rest/api/3/search` (POST with JQL)
- **Create**: `/rest/api/3/issue` (POST)
- **Update**: `/rest/api/3/issue/{issueKeyOrId}` (PUT)
- **Transitions**: `/rest/api/3/issue/{issueKeyOrId}/transitions` (GET)

## Error Response Patterns

### Common HTTP Status Codes
- **200**: Success
- **400**: Bad Request (invalid parameters)
- **401**: Unauthorized (invalid credentials)
- **403**: Forbidden (insufficient permissions)
- **404**: Not Found (issue doesn't exist)
- **429**: Too Many Requests (rate limit exceeded)
- **500**: Internal Server Error

### Error Response Structure
```json
{
  "errorMessages": ["Error message here"],
  "errors": {
    "field_name": "Field-specific error message"
  }
}
```

## API Version Considerations

### REST API v3
- **Current**: Latest stable version
- **Features**: Full issue management, modern field types
- **Compatibility**: Best for new integrations

### REST API v2
- **Legacy**: Older version, still supported
- **Features**: Basic issue operations
- **Usage**: Avoid for new development

## Best Practices

### Request Headers
- **Accept**: `application/json`
- **Content-Type**: `application/json` (for POST/PUT)
- **User-Agent**: Identify your application

### Error Handling
- Always check HTTP status codes
- Parse error messages for user feedback
- Implement retry logic for transient failures
- Log errors for debugging

### Performance
- Use field filtering to reduce response size
- Implement caching for frequently accessed data
- Batch requests when possible
- Monitor rate limit usage
