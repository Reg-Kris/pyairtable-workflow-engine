"""Simple cron-based workflow scheduler."""
import asyncio
import logging
from datetime import datetime
from croniter import croniter
from sqlalchemy.orm import Session
from models import WorkflowDB, WorkflowStatus, get_db
from executor import WorkflowExecutor

logger = logging.getLogger(__name__)

class WorkflowScheduler:
    """Simple cron scheduler for workflows."""
    
    def __init__(self):
        self.executor = WorkflowExecutor()
        self.running = False
    
    async def start(self):
        """Start the scheduler."""
        self.running = True
        logger.info("Workflow scheduler started")
        
        while self.running:
            try:
                await self._check_and_execute_workflows()
                await asyncio.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
                await asyncio.sleep(60)
    
    def stop(self):
        """Stop the scheduler."""
        self.running = False
        logger.info("Workflow scheduler stopped")
    
    async def _check_and_execute_workflows(self):
        """Check for workflows that need to be executed."""
        db = next(get_db())
        try:
            workflows = db.query(WorkflowDB).filter(
                WorkflowDB.status == WorkflowStatus.ACTIVE,
                WorkflowDB.schedule.isnot(None)
            ).all()
            
            current_time = datetime.utcnow()
            
            for workflow in workflows:
                if self._should_execute(workflow.schedule, current_time):
                    logger.info(f"Executing scheduled workflow: {workflow.name}")
                    try:
                        await self.executor.execute_workflow(workflow.id, db)
                    except Exception as e:
                        logger.error(f"Failed to execute workflow {workflow.id}: {e}")
        finally:
            db.close()
    
    def _should_execute(self, cron_expression: str, current_time: datetime) -> bool:
        """Check if workflow should execute based on cron expression."""
        try:
            cron = croniter(cron_expression, current_time.replace(second=0, microsecond=0))
            next_run = cron.get_next(datetime)
            return (next_run - current_time).total_seconds() < 60
        except Exception as e:
            logger.error(f"Invalid cron expression '{cron_expression}': {e}")
            return False