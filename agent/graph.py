"""
Coder Buddy - Enhanced Agent Graph
Multi-agent system with Planner, Architect, Coder, and Reviewer agents
"""

import logging
import uuid
from typing import TypedDict, Optional, Annotated, Sequence
from datetime import datetime

from dotenv import load_dotenv
from langchain_core.globals import set_verbose, set_debug
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from langchain_groq.chat_models import ChatGroq
from langgraph.constants import END
from langgraph.graph import StateGraph
from langgraph.prebuilt import create_react_agent

from agent.config import get_config
from agent.states import (
    Plan, TaskPlan, CoderState, CodeReview, CodeReviewFinding,
    AgentStatusileSpec, ImplementationTask, CodeQuality
)
from agent.prompts import (
    planner_prompt, architect_prompt, coder_system_prompt,
    coder_task_prompt, reviewer_prompt
)
from agent.tool import (
    read_file, write_file, list_files, get_current_directory,
    file_exists, search_in_files, get_project_structure,
    init_project_root, get_coding_tools
)

# Load environment
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("coder-buddy")

# Get configuration
config = get_config()

# Configure debug/verbose based on config
if config.agent.debug_mode:
    set_debug(True)
    logger.setLevel(logging.DEBUG)
if config.agent.verbose_mode:
    set_verbose(True)


# ============================================
# LLM Setup
# ============================================

def get_llm():
    """Get the configured LLM instance"""
    return ChatGroq(
        model=config.model.model_name,
        temperature=config.model.temperature,
    )


llm = get_llm()


# ============================================
# State Definition
# ============================================

class GraphState(TypedDict):
    """State passed between agents in the graph"""
    # Input
    user_prompt: str
    
    # Planning
    plan: Optional[Plan]
    
    # Architecture
    task_plan: Optional[TaskPlan]
    
    # Coding
    coder_state: Optional[CoderState]
    
    # Review
    code_review: Optional[CodeReview]
    
    # Control flow
    status: str
    current_agent: str
    error_message: Optional[str]
    iteration_count: int


# ============================================
# Agent Functions
# ============================================

def planner_agent(state: GraphState) -> GraphState:
    """
    Planner Agent: Converts user prompt into a structured project plan.
    """
    logger.info("🎯 Planner Agent: Creating project plan...")
    
    try:
        user_prompt = state["user_prompt"]
        
        # Generate plan using structured output
        response = llm.with_structured_output(Plan).invoke(
            planner_prompt(user_prompt)
        )
        
        if response is None:
            raise ValueError("Planner did not return a valid plan")
        
        # Ensure files have unique IDs (using path as ID for now)
        for file in response.files:
            if not hasattr(file, 'priority') or file.priority is None:
                file.priority = 1
        
        logger.info(f"✅ Plan created: {response.name} with {len(response.files)} files")
        logger.debug(f"Features: {response.features}")
        
        return {
            **state,
            "plan": response,
            "current_agent": "planner",
            "status": "planning_complete"
        }
    
    except Exception as e:
        logger.error(f"❌ Planner error: {str(e)}")
        return {
            **state,
            "error_message": f"Planning failed: {str(e)}",
            "status": "error"
        }


def architect_agent(state: GraphState) -> GraphState:
    """
    Architect Agent: Breaks down the plan into implementation tasks.
    """
    logger.info("🏗️ Architect Agent: Creating task breakdown...")
    
    try:
        plan = state["plan"]
        if plan is None:
            raise ValueError("No plan available for architect")
        
        # Try structured output first
        try:
            response = llm.with_structured_output(TaskPlan).invoke(
                architect_prompt(plan.model_dump_json())
            )
        except Exception as struct_error:
            # Fallback: Try to parse JSON from text response
            logger.warning(f"Structured output failed, trying JSON parsing: {str(struct_error)}")
            
            import json
            import re
            
            text_response = llm.invoke(architect_prompt(plan.model_dump_json()))
            content = text_response.content if hasattr(text_response, 'content') else str(text_response)
            
            # Extract JSON from markdown code blocks
            # Try to match both array [...] and object {...} formats
            json_match = re.search(r'```(?:json)?\s*(\[.*?\]|\{.*?\})\s*```', content, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                # Try to find JSON object with implementation_steps
                json_match = re.search(r'\{.*"implementation_steps".*\}', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                else:
                    # Try to find a raw JSON array
                    json_match = re.search(r'\[\s*\{.*?"filepath".*?\}\s*\]', content, re.DOTALL)
                    if json_match:
                        json_str = json_match.group(0)
                    else:
                        raise ValueError("Could not extract JSON from response")
            
            # Parse JSON
            data = json.loads(json_str)
            
            # Handle both formats: array or object with implementation_steps
            if isinstance(data, list):
                # LLM returned array directly
                response = TaskPlan(implementation_steps=data)
            elif isinstance(data, dict) and "implementation_steps" in data:
                # LLM returned proper object
                response = TaskPlan(**data)
            else:
                raise ValueError(f"Unexpected JSON structure: {type(data)}")
        
        if response is None:
            raise ValueError("Architect did not return a valid task plan")
        
        # Ensure tasks have IDs and status
        for i, task in enumerate(response.implementation_steps):
            if not task.id:
                task.id = f"task-{i+1:02d}"
            if not hasattr(task, 'status') or task.status is None:
                task.status = AgentStatus.PENDING
        
        # Store reference to plan
        response.plan = plan
        
        logger.info(f"✅ Created {len(response.implementation_steps)} implementation tasks")
        
        return {
            **state,
            "task_plan": response,
            "current_agent": "architect",
            "status": "architecture_complete"
        }
    
    except Exception as e:
        error_msg = str(e)
        logger.error(f"❌ Architect error: {error_msg}")
        
        # Provide more helpful error message
        if "Could not extract JSON" in error_msg:
            logger.error("💡 Tip: The LLM response didn't contain valid JSON. This might be due to:")
            logger.error("   - API rate limiting")
            logger.error("   - Model output format issues")
            logger.error("   - Try again or use a different model")
        
        return {
            **state,
            "error_message": f"Architecture planning failed: {error_msg}",
            "status": "error",
            "current_agent": "architect"
        }


def coder_agent(state: GraphState) -> GraphState:
    """
    Coder Agent: Implements one task at a time using tools.
    """
    logger.info("💻 Coder Agent: Implementing task...")
    
    try:
        # Initialize or get coder state
        coder_state = state.get("coder_state")
        if coder_state is None:
            task_plan = state["task_plan"]
            if task_plan is None:
                raise ValueError("No task plan available")
            coder_state = CoderState(task_plan=task_plan, current_step_idx=0)
        
        # Check if all tasks are complete
        steps = coder_state.task_plan.implementation_steps
        if coder_state.current_step_idx >= len(steps):
            logger.info("✅ All tasks completed!")
            return {
                **state,
                "coder_state": coder_state,
                "status": "coding_complete",
                "current_agent": "coder"
            }
        
        # Get current task
        current_task = steps[coder_state.current_step_idx]
        task_num = coder_state.current_step_idx + 1
        total_tasks = len(steps)
        
        logger.info(f"📝 Task {task_num}/{total_tasks}: {current_task.filepath}")
        
        # Read existing file content
        existing_content = read_file.invoke(current_task.filepath)
        
        # Get related file context (files this depends on)
        related_files = {}
        for dep in current_task.dependencies:
            for step in steps:
                if step.id == dep:
                    content = read_file.invoke(step.filepath)
                    if content and not content.startswith("ERROR"):
                        related_files[step.filepath] = content
        
        # Build prompts
        system_prompt = coder_system_prompt()
        user_prompt = coder_task_prompt(
            task_description=current_task.task_description,
            filepath=current_task.filepath,
            existing_content=existing_content,
            related_files=related_files if related_files else None
        )
        
        # Create and invoke the coder agent with tools
        coder_tools = get_coding_tools()
        react_agent = create_react_agent(llm, coder_tools)
        
        result = react_agent.invoke({
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        })
        
        # Mark task as complete and track file
        current_task.status = AgentStatus.COMPLETED
        if current_task.filepath not in coder_state.files_created:
            coder_state.files_created.append(current_task.filepath)
        
        # Move to next task
        coder_state.current_step_idx += 1
        
        progress = coder_state.task_plan.get_progress()
        logger.info(f"📊 Progress: {progress['completed']}/{progress['total']} ({progress['percentage']:.0f}%)")
        
        return {
            **state,
            "coder_state": coder_state,
            "current_agent": "coder",
            "status": "coding_in_progress",
            "iteration_count": state.get("iteration_count", 0) + 1
        }
    
    except Exception as e:
        logger.error(f"❌ Coder error: {str(e)}")
        
        # Track error but continue with next task
        if coder_state:
            coder_state.errors.append(str(e))
            coder_state.current_step_idx += 1
        
        return {
            **state,
            "coder_state": coder_state,
            "current_agent": "coder",
            "status": "coding_in_progress",  # Continue despite error
            "iteration_count": state.get("iteration_count", 0) + 1
        }


def reviewer_agent(state: GraphState) -> GraphState:
    """
    Reviewer Agent: Reviews the generated code for quality.
    """
    logger.info("🔍 Reviewer Agent: Reviewing code...")
    
    try:
        if not config.agent.enable_code_review:
            logger.info("⏭️ Code review disabled, skipping...")
            return {
                **state,
                "current_agent": "reviewer",
                "status": "review_skipped"
            }
        
        coder_state = state.get("coder_state")
        plan = state.get("plan")
        
        if not coder_state or not plan:
            raise ValueError("Missing coder state or plan for review")
        
        # Collect all generated files
        files_to_review = {}
        for filepath in coder_state.files_created:
            content = read_file.invoke(filepath)
            if content and not content.startswith("ERROR"):
                files_to_review[filepath] = content
        
        if not files_to_review:
            logger.warning("No files to review")
            return {
                **state,
                "code_review": CodeReview(
                    overall_quality=CodeQuality.ACCEPTABLE,
                    findings=[],
                    summary="No files were generated to review.",
                    approved=True
                ),
                "current_agent": "reviewer",
                "status": "review_complete"
            }
        
        # Generate review
        response = llm.with_structured_output(CodeReview).invoke(
            reviewer_prompt(files_to_review, plan.model_dump_json())
        )
        
        if response is None:
            # Default to approved if review fails
            response = CodeReview(
                overall_quality=CodeQuality.ACCEPTABLE,
                findings=[],
                summary="Review could not be completed, defaulting to approved.",
                approved=True
            )
        
        logger.info(f"✅ Review complete: {response.overall_quality} - {'Approved' if response.approved else 'Needs work'}")
        
        return {
            **state,
            "code_review": response,
            "current_agent": "reviewer",
            "status": "review_complete"
        }
    
    except Exception as e:
        logger.error(f"❌ Reviewer error: {str(e)}")
        return {
            **state,
            "code_review": CodeReview(
                overall_quality=CodeQuality.ACCEPTABLE,
                findings=[],
                summary=f"Review failed: {str(e)}",
                approved=True  # Don't block on review errors
            ),
            "current_agent": "reviewer",
            "status": "review_complete"
        }


# ============================================
# Routing Functions
# ============================================

def should_continue_coding(state: GraphState) -> str:
    """Determine if coder should continue or move to review"""
    coder_state = state.get("coder_state")
    
    # Check for errors
    if state.get("status") == "error":
        return "end"
    
    # Check iteration limit
    if state.get("iteration_count", 0) >= config.agent.max_iterations:
        logger.warning("⚠️ Max iterations reached")
        return "reviewer" if config.agent.enable_code_review else "end"
    
    # Check if all tasks complete
    if coder_state and coder_state.is_complete():
        return "reviewer" if config.agent.enable_code_review else "end"
    
    return "coder"


def should_end_workflow(state: GraphState) -> str:
    """Determine final routing after review"""
    if state.get("status") == "error":
        return "end"
    
    code_review = state.get("code_review")
    if code_review and not code_review.approved:
        # Could route back to coder for fixes in future version
        logger.info("⚠️ Code review found issues, but proceeding anyway")
    
    return "end"


# ============================================
# Build the Graph
# ============================================

def create_agent_graph():
    """Create and compile the agent workflow graph"""
    
    # Create state graph
    graph = StateGraph(GraphState)
    
    # Add nodes
    graph.add_node("planner", planner_agent)
    graph.add_node("architect", architect_agent)
    graph.add_node("coder", coder_agent)
    graph.add_node("reviewer", reviewer_agent)
    
    # Set entry point
    graph.set_entry_point("planner")
    
    # Conditional edge after planner
    graph.add_conditional_edges(
        "planner",
        lambda state: "architect" if state.get("status") != "error" else "end",
        {
            "architect": "architect",
            "end": END
        }
    )
    
    # Conditional edge after architect
    graph.add_conditional_edges(
        "architect",
        lambda state: "coder" if state.get("status") == "architecture_complete" else "end",
        {
            "coder": "coder",
            "end": END
        }
    )
    
    # Conditional edge for coder loop
    graph.add_conditional_edges(
        "coder",
        should_continue_coding,
        {
            "coder": "coder",
            "reviewer": "reviewer",
            "end": END
        }
    )
    
    # Reviewer to end
    graph.add_edge("reviewer", END)
    
    return graph.compile()


# Create the compiled agent
agent = create_agent_graph()


# ============================================
# Public Interface
# ============================================

def run_agent(user_prompt: str) -> dict:
    """
    Run the complete agent workflow.
    
    Args:
        user_prompt: The user's project request
    
    Returns:
        Final state with all results
    """
    logger.info(f"🚀 Starting agent workflow for: {user_prompt[:50]}...")
    
    # Initialize project root
    init_project_root()
    
    # Prepare initial state
    initial_state: GraphState = {
        "user_prompt": user_prompt,
        "plan": None,
        "task_plan": None,
        "coder_state": None,
        "code_review": None,
        "status": "started",
        "current_agent": "",
        "error_message": None,
        "iteration_count": 0
    }
    
    # Run the agent
    try:
        result = agent.invoke(
            initial_state,
            {"recursion_limit": config.agent.recursion_limit}
        )
        
        logger.info("✅ Agent workflow completed successfully!")
        return result
    
    except Exception as e:
        logger.error(f"❌ Agent workflow failed: {str(e)}")
        return {
            **initial_state,
            "status": "error",
            "error_message": str(e)
        }


# ============================================
# CLI Entry Point
# ============================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
    else:
        prompt = "Build a colorful modern todo app with HTML, CSS, and JavaScript"
    
    print(f"\n{'='*60}")
    print("🤖 Coder Buddy - AI Coding Assistant")
    print(f"{'='*60}\n")
    print(f"📝 Request: {prompt}\n")
    
    result = run_agent(prompt)
    
    print(f"\n{'='*60}")
    print("📊 Results Summary")
    print(f"{'='*60}\n")
    
    if result.get("plan"):
        plan = result["plan"]
        print(f"📦 Project: {plan.name}")
        print(f"📝 Description: {plan.description}")
        print(f"🛠️ Tech Stack: {plan.techstack}")
        print(f"✨ Features: {len(plan.features)}")
        print(f"📁 Files: {len(plan.files)}")
    
    if result.get("coder_state"):
        cs = result["coder_state"]
        print(f"\n📂 Files Created: {len(cs.files_created)}")
        for f in cs.files_created:
            print(f"   • {f}")
        if cs.errors:
            print(f"\n⚠️ Errors: {len(cs.errors)}")
            for e in cs.errors[:3]:
                print(f"   • {e[:100]}")
    
    if result.get("code_review"):
        review = result["code_review"]
        print(f"\n🔍 Code Review: {review.overall_quality}")
        print(f"   Approved: {'✅' if review.approved else '❌'}")
    
    print(f"\n🏁 Final Status: {result.get('status', 'unknown')}")
    print(f"{'='*60}\n")