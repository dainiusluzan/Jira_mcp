"""
Configuration management for Jira MCP Server.

This module handles all configuration loading, validation, and provides
type-safe access to environment variables and settings.
"""

import os
from typing import Optional
from pydantic import Field, validator, HttpUrl
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with validation."""
    
    # Jira Configuration
    jira_base_url: HttpUrl = Field(
        description="Base URL for Jira instance (e.g., https://company.atlassian.net)"
    )
    jira_email: str = Field(
        description="Email address for Jira authentication"
    )
    jira_api_token: str = Field(
        description="API token for Jira authentication"
    )
    
    # Server Configuration
    server_host: str = Field(
        default="0.0.0.0",
        description="Host address to bind the server to"
    )
    server_port: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="Port number for the server"
    )
    
    # MCP Configuration
    mcp_server_name: str = Field(
        default="jira-mcp-server",
        description="Name of the MCP server"
    )
    
    # HTTP Client Configuration
    http_timeout: float = Field(
        default=30.0,
        gt=0,
        description="HTTP request timeout in seconds"
    )
    http_max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Maximum number of HTTP retries"
    )
    
    # Logging Configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)"
    )
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Logging format string"
    )
    
    # Rate Limiting
    rate_limit_requests_per_hour: int = Field(
        default=1000,
        gt=0,
        description="Maximum requests per hour to Jira API"
    )
    rate_limit_burst: int = Field(
        default=10,
        gt=0,
        description="Maximum burst requests per second to Jira API"
    )
    
    @validator('jira_base_url')
    def validate_jira_url(cls, v):
        """Validate Jira URL format."""
        url_str = str(v)
        if not any(domain in url_str.lower() for domain in ['atlassian.net', 'jira.com', 'localhost']):
            raise ValueError("Jira URL must be a valid Atlassian domain or localhost")
        return v
    
    @validator('jira_email')
    def validate_email(cls, v):
        """Validate email format."""
        if '@' not in v or '.' not in v:
            raise ValueError("Invalid email format")
        return v
    
    @validator('jira_api_token')
    def validate_api_token(cls, v):
        """Validate API token format."""
        if len(v) < 10:
            raise ValueError("API token must be at least 10 characters long")
        return v
    
    @validator('log_level')
    def validate_log_level(cls, v):
        """Validate log level."""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of: {', '.join(valid_levels)}")
        return v.upper()
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance - will be created when first accessed
_settings_instance = None


def get_settings() -> Settings:
    """Get the global settings instance."""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance


def validate_configuration() -> bool:
    """
    Validate that all required configuration is present and valid.
    
    Returns:
        True if configuration is valid, raises exception otherwise
        
    Raises:
        ValueError: If any required configuration is missing or invalid
    """
    try:
        # This will raise validation errors if any required fields are missing
        _ = Settings()
        return True
    except Exception as e:
        raise ValueError(f"Configuration validation failed: {str(e)}")


def print_configuration_summary():
    """Print a summary of the current configuration (without sensitive data)."""
    current_settings = get_settings()
    print("=== Jira MCP Server Configuration ===")
    print(f"Jira Base URL: {current_settings.jira_base_url}")
    print(f"Jira Email: {current_settings.jira_email}")
    print(f"Jira API Token: {'*' * min(len(current_settings.jira_api_token), 8)}...")
    print(f"Server Host: {current_settings.server_host}")
    print(f"Server Port: {current_settings.server_port}")
    print(f"MCP Server Name: {current_settings.mcp_server_name}")
    print(f"HTTP Timeout: {current_settings.http_timeout}s")
    print(f"HTTP Max Retries: {current_settings.http_max_retries}")
    print(f"Log Level: {current_settings.log_level}")
    print(f"Rate Limit: {current_settings.rate_limit_requests_per_hour}/hour, {current_settings.rate_limit_burst}/sec burst")
    print("=====================================")


if __name__ == "__main__":
    # Test configuration loading
    try:
        validate_configuration()
        print("✅ Configuration validation successful!")
        print_configuration_summary()
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        exit(1)
