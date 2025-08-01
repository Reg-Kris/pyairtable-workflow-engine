# Workflow Automation Engine

A simple workflow automation engine built with FastAPI that executes sequences of API calls with cron-based scheduling and SQLite storage.

## Architecture

- **main.py** (180 lines) - FastAPI application with workflow management endpoints
- **models.py** (80 lines) - SQLAlchemy models and Pydantic schemas for workflows and executions
- **executor.py** (100 lines) - Workflow execution engine with MCP tool integration
- **scheduler.py** (40 lines) - Simple cron-based scheduler for automated workflow execution
- **requirements.txt** (10 lines) - Minimal Python dependencies

## Core Features

### Workflow Management
- Create workflows with sequential steps
- Each step calls an MCP tool with parameters
- Support for cron-based scheduling
- Workflow status management (active/paused/disabled)

### Execution Engine
- Sequential step execution
- Mock MCP tool registry (easily replaceable with real MCP client)
- Comprehensive error handling and logging
- Execution result tracking

### Scheduling
- Cron expression validation
- Automatic workflow execution based on schedule
- Minute-level precision checking

## API Endpoints

```
POST   /workflows                    - Create workflow
GET    /workflows                    - List workflows
GET    /workflows/{id}               - Get specific workflow
PUT    /workflows/{id}               - Update workflow
DELETE /workflows/{id}               - Delete workflow
POST   /workflows/{id}/execute       - Execute workflow manually
GET    /workflows/{id}/executions    - Get execution history
GET    /executions/{id}              - Get execution result
GET    /health                       - Health check
```

## Example Usage

### Create Workflow
```bash
curl -X POST http://localhost:8000/workflows \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Daily Data Sync",
    "steps": [
      {"tool": "list_tables", "params": {"base_id": "appXXX"}},
      {"tool": "export_table_csv", "params": {"table_id": "tblYYY"}}
    ],
    "schedule": "0 9 * * *"
  }'
```

### Execute Workflow
```bash
curl -X POST http://localhost:8000/workflows/1/execute
```

### List Workflows
```bash
curl http://localhost:8000/workflows
```

## Database Schema

### Workflows Table
- `id` - Primary key
- `name` - Workflow name
- `steps` - JSON array of workflow steps
- `schedule` - Cron expression
- `status` - Workflow status
- `created_at`, `updated_at` - Timestamps

### Executions Table
- `id` - Primary key
- `workflow_id` - Foreign key to workflows
- `status` - Execution status (pending/running/success/failed)
- `result` - JSON execution results
- `error_message` - Error details if failed
- `started_at`, `completed_at` - Timestamps

## MCP Tool Integration

The executor includes a mock tool registry with these tools:
- `list_tables` - List Airtable tables
- `export_table_csv` - Export table data as CSV
- `get_table_data` - Retrieve table records
- `create_record` - Create new record
- `update_record` - Update existing record
- `delete_record` - Delete record

To integrate with real MCP tools, replace the mock implementations in `MCPToolRegistry` with actual MCP client calls.

## Running the Application

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py

# Server runs on http://localhost:8000
# API docs available at http://localhost:8000/docs
```

## Configuration

- SQLite database file: `workflows.db`
- Scheduler check interval: 60 seconds
- Default server port: 8000

## Error Handling

- Comprehensive exception handling in workflow execution
- Failed steps stop workflow execution
- Detailed error logging and result tracking
- HTTP error responses with appropriate status codes

## Extensibility

- Easy to add new MCP tools to the registry
- Workflow steps support arbitrary parameters
- Pluggable scheduler backend
- Database models support additional metadata

This implementation provides a solid foundation for workflow automation while keeping the codebase simple and maintainable within the 400-line constraint.