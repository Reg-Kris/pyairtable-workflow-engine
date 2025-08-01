"""Workflow models and database schema."""
from datetime import datetime
from enum import Enum
from typing import List, Dict, Any, Optional
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pydantic import BaseModel, Field
import json

Base = declarative_base()

class WorkflowStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    DISABLED = "disabled"

class ExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running" 
    SUCCESS = "success"
    FAILED = "failed"

# SQLAlchemy Models
class WorkflowDB(Base):
    __tablename__ = "workflows"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    steps = Column(Text, nullable=False)  # JSON string
    schedule = Column(String(100), nullable=True)  # Cron expression
    status = Column(String(20), default=WorkflowStatus.ACTIVE)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ExecutionDB(Base):
    __tablename__ = "executions"
    
    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(Integer, nullable=False, index=True)
    status = Column(String(20), default=ExecutionStatus.PENDING)
    result = Column(Text, nullable=True)  # JSON string
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

# Pydantic Models
class WorkflowStep(BaseModel):
    tool: str = Field(..., description="MCP tool name")
    params: Dict[str, Any] = Field(default_factory=dict, description="Tool parameters")

class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    steps: List[WorkflowStep] = Field(..., min_items=1)
    schedule: Optional[str] = Field(None, description="Cron expression")

class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    steps: Optional[List[WorkflowStep]] = None
    schedule: Optional[str] = None
    status: Optional[WorkflowStatus] = None

class Workflow(BaseModel):
    id: int
    name: str
    steps: List[WorkflowStep]
    schedule: Optional[str]
    status: WorkflowStatus
    created_at: datetime
    updated_at: datetime

class ExecutionResult(BaseModel):
    execution_id: int
    workflow_id: int
    status: ExecutionStatus
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None

# Database setup
DATABASE_URL = "sqlite:///./workflows.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def create_tables():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()