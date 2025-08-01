"""FastAPI workflow automation engine."""
import asyncio, json, logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from croniter import croniter

from models import (
    WorkflowDB, ExecutionDB, Workflow, WorkflowCreate, WorkflowUpdate,
    ExecutionResult, WorkflowStatus, ExecutionStatus, WorkflowStep,
    create_tables, get_db
)
from executor import WorkflowExecutor
from scheduler import WorkflowScheduler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
scheduler = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global scheduler
    create_tables()
    scheduler = WorkflowScheduler()
    scheduler_task = asyncio.create_task(scheduler.start())
    logger.info("Application started")
    yield
    if scheduler:
        scheduler.stop()
    if not scheduler_task.done():
        scheduler_task.cancel()
    logger.info("Application shutdown")

app = FastAPI(title="Workflow Automation Engine", lifespan=lifespan)
executor = WorkflowExecutor()

def validate_cron_expression(cron_expr: str) -> bool:
    try:
        croniter(cron_expr)
        return True
    except:
        return False

def workflow_db_to_pydantic(workflow_db: WorkflowDB) -> Workflow:
    steps = json.loads(workflow_db.steps)
    return Workflow(
        id=workflow_db.id, name=workflow_db.name,
        steps=[WorkflowStep(**step) for step in steps],
        schedule=workflow_db.schedule, status=WorkflowStatus(workflow_db.status),
        created_at=workflow_db.created_at, updated_at=workflow_db.updated_at
    )

def execution_db_to_pydantic(execution_db: ExecutionDB) -> ExecutionResult:
    result = None
    if execution_db.result:
        try:
            result = json.loads(execution_db.result)
        except:
            pass
    return ExecutionResult(
        execution_id=execution_db.id, workflow_id=execution_db.workflow_id,
        status=ExecutionStatus(execution_db.status), result=result,
        error_message=execution_db.error_message, started_at=execution_db.started_at,
        completed_at=execution_db.completed_at
    )

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

@app.post("/workflows", response_model=Workflow)
async def create_workflow(workflow: WorkflowCreate, db: Session = Depends(get_db)):
    if workflow.schedule and not validate_cron_expression(workflow.schedule):
        raise HTTPException(status_code=400, detail="Invalid cron expression")
    workflow_db = WorkflowDB(
        name=workflow.name,
        steps=json.dumps([step.dict() for step in workflow.steps]),
        schedule=workflow.schedule
    )
    db.add(workflow_db)
    db.commit()
    db.refresh(workflow_db)
    return workflow_db_to_pydantic(workflow_db)

@app.get("/workflows", response_model=List[Workflow])
async def list_workflows(skip: int = 0, limit: int = 100, status: Optional[WorkflowStatus] = None, db: Session = Depends(get_db)):
    query = db.query(WorkflowDB)
    if status:
        query = query.filter(WorkflowDB.status == status)
    workflows = query.offset(skip).limit(limit).all()
    return [workflow_db_to_pydantic(w) for w in workflows]

@app.get("/workflows/{workflow_id}", response_model=Workflow)
async def get_workflow(workflow_id: int, db: Session = Depends(get_db)):
    workflow = db.query(WorkflowDB).filter(WorkflowDB.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow_db_to_pydantic(workflow)

@app.put("/workflows/{workflow_id}", response_model=Workflow)
async def update_workflow(workflow_id: int, workflow_update: WorkflowUpdate, db: Session = Depends(get_db)):
    workflow = db.query(WorkflowDB).filter(WorkflowDB.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if workflow_update.name:
        workflow.name = workflow_update.name
    if workflow_update.steps:
        workflow.steps = json.dumps([step.dict() for step in workflow_update.steps])
    if workflow_update.schedule is not None:
        if workflow_update.schedule and not validate_cron_expression(workflow_update.schedule):
            raise HTTPException(status_code=400, detail="Invalid cron expression")
        workflow.schedule = workflow_update.schedule
    if workflow_update.status:
        workflow.status = workflow_update.status
    workflow.updated_at = datetime.utcnow()
    db.commit()
    return workflow_db_to_pydantic(workflow)

@app.post("/workflows/{workflow_id}/execute")
async def run_workflow(workflow_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    workflow = db.query(WorkflowDB).filter(WorkflowDB.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    try:
        execution_id = await executor.execute_workflow(workflow_id, db)
        return {"execution_id": execution_id, "status": "started"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/workflows/{workflow_id}/executions", response_model=List[ExecutionResult])
async def get_workflow_executions(workflow_id: int, skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    executions = db.query(ExecutionDB).filter(
        ExecutionDB.workflow_id == workflow_id
    ).order_by(ExecutionDB.started_at.desc()).offset(skip).limit(limit).all()
    return [execution_db_to_pydantic(ex) for ex in executions]

@app.get("/executions/{execution_id}", response_model=ExecutionResult)
async def get_execution_result(execution_id: int, db: Session = Depends(get_db)):
    execution = db.query(ExecutionDB).filter(ExecutionDB.id == execution_id).first()
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    return execution_db_to_pydantic(execution)

@app.delete("/workflows/{workflow_id}")
async def delete_workflow(workflow_id: int, db: Session = Depends(get_db)):
    workflow = db.query(WorkflowDB).filter(WorkflowDB.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    db.delete(workflow)
    db.commit()
    return {"message": "Workflow deleted successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)