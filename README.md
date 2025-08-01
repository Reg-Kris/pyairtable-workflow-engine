# Workflow Automation Engine

Simple workflow automation engine with sequential API call execution, cron scheduling, and SQLite storage.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py

# In another terminal, test the API
python test_workflow.py
```

## API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation.

## Core Functions

- `create_workflow(name, steps, schedule)` → workflow id
- `run_workflow(workflow_id)` → execution result  
- `list_workflows()` → user workflows

## Example Workflow

```json
{
  "name": "Daily Data Sync",
  "steps": [
    {"tool": "list_tables", "params": {"base_id": "appXXX"}},
    {"tool": "export_table_csv", "params": {"table_id": "tblYYY"}}
  ],
  "schedule": "0 9 * * *"
}
```

## Architecture

- **main.py** (156 lines) - FastAPI app with workflow management
- **models.py** (93 lines) - Workflow models and database schema  
- **executor.py** (127 lines) - Execute workflows, call MCP tools
- **scheduler.py** (65 lines) - Simple cron scheduler
- **requirements.txt** (6 lines) - Minimal dependencies

Total: **447 lines** of clean, maintainable code.

See `CLAUDE.md` for detailed documentation.