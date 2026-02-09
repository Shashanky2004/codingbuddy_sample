"""
Coder Buddy - Enhanced State Definitions
Comprehensive state management for the multi-agent system
"""

from typing import Optional, Literal, Any
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# ============================================
# Enums for Status Tracking
# ============================================

class AgentStatus(str, Enum):
    """Status of agent execution"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class ProjectComplexity(str, Enum):
    """Estimated project complexity"""
    SIMPLE = "simple"       # Single file, basic functionality
    MODERATE = "moderate"   # Few files, some features
    COMPLEX = "complex"     # Multiple files, many features
    ADVANCED = "advanced"   # Full application with integrations


class CodeQuality(str, Enum):
    """Code quality rating"""
    EXCELLENT = "excellent"
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    NEEDS_IMPROVEMENT = "needs_improvement"
    POOR = "poor"


# ============================================
# File and Task Models
# ============================================

class FileSpec(BaseModel):
    """Specification for a file to be created"""
    path: str = Field(description="Relative path of the file within project root")
    purpose: str = Field(description="Purpose and functionality of this file")
    language: Optional[str] = Field(None, description="Programming language (auto-detected if not provided)")
    dependencies: list[str] = Field(default_factory=list, description="Files this depends on")
    priority: int = Field(default=1, ge=1, le=10, description="Implementation priority (1=highest)")


class ImplementationTask(BaseModel):
    """A single implementation task for the coder agent"""
    id: str = Field(description="Unique task identifier")
    filepath: str = Field(description="Path to the file to be modified/created")
    task_description: str = Field(description="Detailed description of what to implement")
    dependencies: list[str] = Field(default_factory=list, description="Task IDs this depends on")
    estimated_lines: Optional[int] = Field(None, description="Estimated lines of code")
    status: AgentStatus = Field(default=AgentStatus.PENDING)
    
    class Config:
        use_enum_values = True


class CodeReviewFinding(BaseModel):
    """A finding from code review"""
    severity: Literal["error", "warning", "suggestion", "info"] = Field(description="Severity level")
    filepath: str = Field(description="File where issue was found")
    line: Optional[int] = Field(None, description="Line number if applicable")
    message: str = Field(description="Description of the finding")
    suggestion: Optional[str] = Field(None, description="Suggested fix")


# ============================================
# Main State Models
# ============================================

class Plan(BaseModel):
    """Complete project plan from the Planner agent"""
    name: str = Field(description="Project name (kebab-case recommended)")
    description: str = Field(description="One-line description of the project")
    techstack: str = Field(description="Technologies to be used (comma-separated)")
    features: list[str] = Field(description="List of features to implement")
    files: list[FileSpec] = Field(description="Files to be created")
    complexity: ProjectComplexity = Field(default=ProjectComplexity.MODERATE)
    estimated_time_minutes: Optional[int] = Field(None, description="Estimated implementation time")
    
    class Config:
        use_enum_values = True


class TaskPlan(BaseModel):
    """Detailed task breakdown from the Architect agent"""
    implementation_steps: list[ImplementationTask] = Field(
        description="Ordered list of implementation tasks"
    )
    plan: Optional[Plan] = Field(None, description="Reference to the original plan")
    total_estimated_lines: Optional[int] = Field(None)
    
    model_config = ConfigDict(extra="allow")
    
    def get_next_task(self) -> Optional[ImplementationTask]:
        """Get the next pending task"""
        for task in self.implementation_steps:
            if task.status == AgentStatus.PENDING:
                return task
        return None
    
    def mark_task_complete(self, task_id: str) -> None:
        """Mark a task as completed"""
        for task in self.implementation_steps:
            if task.id == task_id:
                task.status = AgentStatus.COMPLETED
                break
    
    def get_progress(self) -> dict:
        """Get progress statistics"""
        total = len(self.implementation_steps)
        completed = sum(1 for t in self.implementation_steps if t.status == AgentStatus.COMPLETED)
        return {
            "total": total,
            "completed": completed,
            "remaining": total - completed,
            "percentage": (completed / total * 100) if total > 0 else 0
        }


class CodeReview(BaseModel):
    """Results from the Reviewer agent"""
    overall_quality: CodeQuality
    findings: list[CodeReviewFinding] = Field(default_factory=list)
    summary: str = Field(description="Overall review summary")
    approved: bool = Field(description="Whether code passes review")
    
    class Config:
        use_enum_values = True


class CoderState(BaseModel):
    """State maintained during code generation"""
    task_plan: TaskPlan = Field(description="The task plan being executed")
    current_step_idx: int = Field(default=0, description="Current task index")
    current_file_content: Optional[str] = Field(None, description="Current file being edited")
    files_created: list[str] = Field(default_factory=list, description="Files successfully created")
    files_modified: list[str] = Field(default_factory=list, description="Files that were modified")
    errors: list[str] = Field(default_factory=list, description="Errors encountered")
    
    def is_complete(self) -> bool:
        """Check if all tasks are complete"""
        return self.current_step_idx >= len(self.task_plan.implementation_steps)


# ============================================
# Agent Workflow State
# ============================================

class WorkflowState(BaseModel):
    """Complete state for the agent workflow"""
    # Input
    user_prompt: str = Field(description="Original user request")
    
    # Planning phase
    plan: Optional[Plan] = None
    
    # Architecture phase  
    task_plan: Optional[TaskPlan] = None
    
    # Coding phase
    coder_state: Optional[CoderState] = None
    
    # Review phase
    code_review: Optional[CodeReview] = None
    
    # Metadata
    status: AgentStatus = Field(default=AgentStatus.PENDING)
    current_agent: Optional[str] = Field(None, description="Currently executing agent")
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    class Config:
        use_enum_values = True
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return self.model_dump(exclude_none=True)
    
    def get_duration_seconds(self) -> Optional[float]:
        """Get execution duration in seconds"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


# ============================================
# Event Models for Streaming
# ============================================

class AgentEvent(BaseModel):
    """Event emitted during agent execution"""
    event_type: Literal["start", "progress", "complete", "error", "log"]
    agent: str = Field(description="Agent that emitted this event")
    message: str = Field(description="Event message")
    data: Optional[dict] = Field(None, description="Additional event data")
    timestamp: datetime = Field(default_factory=datetime.now)
    
    def to_sse(self) -> str:
        """Format as Server-Sent Event"""
        import json
        data = self.model_dump(mode="json")
        return f"data: {json.dumps(data)}\n\n"