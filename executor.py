"""Workflow execution engine with MCP tool integration."""
import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from models import WorkflowDB, ExecutionDB, ExecutionStatus, WorkflowStep, get_db

logger = logging.getLogger(__name__)

class MCPToolRegistry:
    """Registry of available MCP tools."""
    
    def __init__(self):
        self.tools = {
            "list_tables": self._list_tables,
            "export_table_csv": self._export_table_csv,
            "get_table_data": self._get_table_data,
            "create_record": self._create_record,
            "update_record": self._update_record,
            "delete_record": self._delete_record,
        }
    
    async def _list_tables(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Mock implementation - replace with actual MCP client."""
        base_id = params.get("base_id", "")
        return {
            "success": True,
            "tables": [
                {"id": "tbl123", "name": "Contacts", "base_id": base_id},
                {"id": "tbl456", "name": "Tasks", "base_id": base_id}
            ]
        }
    
    async def _export_table_csv(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Mock implementation - replace with actual MCP client."""
        table_id = params.get("table_id", "")
        return {
            "success": True,
            "csv_data": "Name,Email\nJohn Doe,john@example.com\nJane Smith,jane@example.com",
            "table_id": table_id
        }
    
    async def _get_table_data(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Mock implementation."""
        return {"success": True, "records": [], "count": 0}
    
    async def _create_record(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Mock implementation."""
        return {"success": True, "record_id": "rec_new123"}
    
    async def _update_record(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Mock implementation."""
        return {"success": True, "updated": True}
    
    async def _delete_record(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Mock implementation."""
        return {"success": True, "deleted": True}
    
    async def execute_tool(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a registered tool."""
        if tool_name not in self.tools:
            raise ValueError(f"Unknown tool: {tool_name}")
        
        try:
            return await self.tools[tool_name](params)
        except Exception as e:
            logger.error(f"Tool {tool_name} failed: {e}")
            return {"success": False, "error": str(e)}

class WorkflowExecutor:
    """Executes workflows step by step."""
    
    def __init__(self):
        self.tool_registry = MCPToolRegistry()
    
    async def execute_workflow(self, workflow_id: int, db: Session) -> int:
        """Execute a workflow and return execution ID."""
        workflow = db.query(WorkflowDB).filter(WorkflowDB.id == workflow_id).first()
        if not workflow:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        # Create execution record
        execution = ExecutionDB(
            workflow_id=workflow_id,
            status=ExecutionStatus.RUNNING
        )
        db.add(execution)
        db.commit()
        db.refresh(execution)
        
        try:
            steps = json.loads(workflow.steps)
            results = []
            
            for i, step_data in enumerate(steps):
                step = WorkflowStep(**step_data)
                logger.info(f"Executing step {i+1}/{len(steps)}: {step.tool}")
                
                result = await self.tool_registry.execute_tool(step.tool, step.params)
                results.append({
                    "step": i + 1,
                    "tool": step.tool,
                    "params": step.params,
                    "result": result
                })
                
                if not result.get("success", False):
                    raise Exception(f"Step {i+1} failed: {result.get('error', 'Unknown error')}")
            
            # Update execution as successful
            execution.status = ExecutionStatus.SUCCESS
            execution.result = json.dumps(results)
            execution.completed_at = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Workflow {workflow_id} execution failed: {e}")
            execution.status = ExecutionStatus.FAILED
            execution.error_message = str(e)
            execution.completed_at = datetime.utcnow()
        
        db.commit()
        return execution.id
    
    async def get_execution_status(self, execution_id: int, db: Session) -> Optional[ExecutionDB]:
        """Get execution status."""
        return db.query(ExecutionDB).filter(ExecutionDB.id == execution_id).first()