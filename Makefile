# Makefile for Jira MCP Server Docker operations

.PHONY: help build build-dev run run-dev stop clean logs test-docker health

# Default target
help:
	@echo "Jira MCP Server - Docker Operations"
	@echo "=================================="
	@echo ""
	@echo "Available commands:"
	@echo "  build        - Build production Docker image"
	@echo "  build-dev    - Build development Docker image"
	@echo "  run          - Run production container"
	@echo "  run-dev      - Run development container with hot reload"
	@echo "  stop         - Stop all containers"
	@echo "  clean        - Remove containers and images"
	@echo "  logs         - View container logs"
	@echo "  test-docker  - Test Docker build and run"
	@echo "  health       - Check container health"
	@echo "  shell        - Open shell in running container"
	@echo ""

# Build production image
build:
	@echo "Building production Docker image..."
	docker build -t jira-mcp-server:latest --target production .

# Build development image
build-dev:
	@echo "Building development Docker image..."
	docker build -t jira-mcp-server:dev --target builder .

# Run production container
run:
	@echo "Starting production container..."
	docker compose up -d jira-mcp-server

# Run development container
run-dev:
	@echo "Starting development container with hot reload..."
	docker compose --profile dev up -d jira-mcp-server-dev

# Stop all containers
stop:
	@echo "Stopping all containers..."
	docker compose down

# Clean up containers and images
clean:
	@echo "Cleaning up containers and images..."
	docker compose down -v --rmi all
	docker system prune -f

# View logs
logs:
	@echo "Viewing container logs..."
	docker compose logs -f

# Test Docker build and run
test-docker: build
	@echo "Testing Docker build and run..."
	@echo "Starting container for testing..."
	docker compose up -d jira-mcp-server
	@echo "Waiting for container to start..."
	@sleep 10
	@echo "Testing health endpoint..."
	@curl -f http://localhost:$${SERVER_PORT:-8000}/health || (echo "Health check failed" && exit 1)
	@echo "Health check passed!"
	@echo "Stopping test container..."
	docker compose down
	@echo "Docker test completed successfully!"

# Check container health
health:
	@echo "Checking container health..."
	@curl -f http://localhost:$${SERVER_PORT:-8000}/health || echo "Health check failed"

# Open shell in running container
shell:
	@echo "Opening shell in running container..."
	docker exec -it jira-mcp-server /bin/bash

# Development shell
shell-dev:
	@echo "Opening shell in development container..."
	docker exec -it jira-mcp-server-dev /bin/bash

# Build and run in one command
deploy: build run
	@echo "Deployment completed!"

# Development workflow
dev: build-dev run-dev
	@echo "Development environment started!"
	@echo "Access the server at: http://localhost:8001"
	@echo "View logs with: make logs"
