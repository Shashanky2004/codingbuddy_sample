"""
Coder Buddy - Enhanced FastAPI Backend Server
Full-featured API with streaming, WebSocket support, and comprehensive endpoints
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from typing import Optional, List, AsyncGenerator
from datetime import datetime

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from agent.config import get_config, update_config
from agent.states import AgentStatus

load_dotenv()

# Get configuration
config = get_config()

# ============================================
# FastAPI App Setup
# ============================================

app = FastAPI(
    title="Coder Buddy API",
    description="AI-powered coding assistant with multi-agent architecture",
    version="2.0.0",
    docs_url="/docs" if config.server.enable_docs else None,
    redoc_url="/redoc" if config.server.enable_docs else None,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.server.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================
# Request/Response Models
# ============================================

class BuildRequest(BaseModel):
    user_prompt: str = Field(..., description="Description of what to build")
    options: Optional[dict] = Field(None, description="Optional configuration overrides")


class ChatRequest(BaseModel):
    message: str = Field(..., description="User message")
    context: Optional[str] = Field(None, description="Additional context")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for continuity")


class FileContent(BaseModel):
    content: str = Field(..., description="File content")


class ConfigUpdate(BaseModel):
    key: str = Field(..., description="Config key (e.g., 'model.temperature')")
    value: str = Field(..., description="New value")


class ProjectFile(BaseModel):
    path: str
    purpose: str
    size: Optional[int] = None
    modified: Optional[str] = None


class BuildStatus(BaseModel):
    id: str
    status: str
    current_agent: Optional[str] = None
    progress: Optional[dict] = None
    error: Optional[str] = None


# In-memory storage for active builds
active_builds: dict[str, dict] = {}

# ============================================
# Project Root Setup
# ============================================

PROJECT_ROOT = config.project.root_dir


# ============================================
# Health & Info Endpoints
# ============================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "coder-buddy",
        "version": "2.0.0",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/info")
async def get_info():
    """Get system information"""
    return {
        "name": "Coder Buddy",
        "version": "2.0.0",
        "model": config.model.model_name,
        "provider": config.model.provider,
        "project_root": str(PROJECT_ROOT),
        "features": {
            "code_review": config.agent.enable_code_review,
            "streaming": True,
            "websocket": True
        }
    }


# ============================================
# Build Endpoints
# ============================================

@app.post("/api/build")
async def build_project(request: BuildRequest, background_tasks: BackgroundTasks):
    """
    Start building a project from user prompt.
    Returns immediately with a build ID for status tracking.
    """
    import uuid
    from agent.tool import init_project_root
    
    build_id = str(uuid.uuid4())[:8]
    
    # Initialize project root
    init_project_root()
    
    # Store build info
    active_builds[build_id] = {
        "id": build_id,
        "status": "queued",
        "user_prompt": request.user_prompt,
        "started_at": datetime.now().isoformat(),
        "current_agent": None,
        "progress": None,
        "result": None,
        "error": None
    }
    
    # Run build in background
    background_tasks.add_task(run_build, build_id, request.user_prompt)
    
    return {
        "build_id": build_id,
        "status": "queued",
        "message": "Build started. Use /api/build/{build_id}/status to track progress."
    }


async def run_build(build_id: str, user_prompt: str):
    """Background task to run the build"""
    try:
        active_builds[build_id]["status"] = "running"
        active_builds[build_id]["current_agent"] = "planner"
        
        # Import here to avoid circular imports
        from agent.graph import run_agent
        
        # Run the agent
        result = run_agent(user_prompt)
        
        # Update build status
        active_builds[build_id]["status"] = "completed" if result.get("status") != "error" else "failed"
        active_builds[build_id]["result"] = {
            "plan": result.get("plan").model_dump() if result.get("plan") else None,
            "files_created": result.get("coder_state").files_created if result.get("coder_state") else [],
            "code_review": result.get("code_review").model_dump() if result.get("code_review") else None
        }
        active_builds[build_id]["completed_at"] = datetime.now().isoformat()
        
    except Exception as e:
        active_builds[build_id]["status"] = "failed"
        active_builds[build_id]["error"] = str(e)


@app.get("/api/build/{build_id}/status")
async def get_build_status(build_id: str):
    """Get the status of a build"""
    if build_id not in active_builds:
        raise HTTPException(status_code=404, detail="Build not found")
    
    return active_builds[build_id]


@app.post("/api/build/sync")
async def build_project_sync(request: BuildRequest):
    """
    Synchronous build - waits for completion.
    Use for smaller projects or when streaming isn't needed.
    """
    try:
        from agent.graph import run_agent
        from agent.tool import init_project_root
        
        init_project_root()
        result = run_agent(request.user_prompt)
        
        return {
            "status": "success" if result.get("status") != "error" else "error",
            "plan": result.get("plan").model_dump() if result.get("plan") else None,
            "files_created": result.get("coder_state").files_created if result.get("coder_state") else [],
            "code_review": result.get("code_review").model_dump() if result.get("code_review") else None,
            "error": result.get("error_message")
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# File Management Endpoints
# ============================================

@app.get("/api/files", response_model=List[ProjectFile])
async def list_files():
    """List all files in the generated project"""
    PROJECT_ROOT.mkdir(parents=True, exist_ok=True)
    
    files = []
    for file_path in PROJECT_ROOT.rglob("*"):
        if file_path.is_file():
            rel_path = file_path.relative_to(PROJECT_ROOT)
            stat = file_path.stat()
            files.append({
                "path": str(rel_path),
                "purpose": get_file_purpose(str(rel_path)),
                "size": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
            })
    
    return sorted(files, key=lambda x: x["path"])


@app.get("/api/files/{file_path:path}")
async def get_file(file_path: str):
    """Get contents of a specific file"""
    full_path = PROJECT_ROOT / file_path
    
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    if not full_path.is_file():
        raise HTTPException(status_code=400, detail="Path is not a file")
    
    # Security check
    try:
        full_path.resolve().relative_to(PROJECT_ROOT.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="Access denied")
    
    content = full_path.read_text(encoding="utf-8")
    stat = full_path.stat()
    
    return {
        "path": file_path,
        "content": content,
        "size": stat.st_size,
        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        "language": get_language(file_path)
    }


@app.put("/api/files/{file_path:path}")
async def save_file(file_path: str, file_content: FileContent):
    """Save content to a file"""
    full_path = PROJECT_ROOT / file_path
    
    # Security check
    try:
        full_path.resolve().relative_to(PROJECT_ROOT.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="Access denied")
    
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_text(file_content.content, encoding="utf-8")
    
    return {
        "status": "saved",
        "path": file_path,
        "size": len(file_content.content.encode('utf-8'))
    }


@app.delete("/api/files/{file_path:path}")
async def delete_file(file_path: str):
    """Delete a file"""
    full_path = PROJECT_ROOT / file_path
    
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    # Security check
    try:
        full_path.resolve().relative_to(PROJECT_ROOT.resolve())
    except ValueError:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if full_path.is_file():
        full_path.unlink()
    else:
        import shutil
        shutil.rmtree(full_path)
    
    return {"status": "deleted", "path": file_path}


@app.get("/api/files/tree")
async def get_file_tree():
    """Get project file tree structure"""
    PROJECT_ROOT.mkdir(parents=True, exist_ok=True)
    
    def build_tree(path: Path) -> dict:
        if path.is_file():
            return {
                "name": path.name,
                "type": "file",
                "path": str(path.relative_to(PROJECT_ROOT)),
                "size": path.stat().st_size
            }
        
        children = []
        for child in sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name)):
            children.append(build_tree(child))
        
        return {
            "name": path.name,
            "type": "directory",
            "path": str(path.relative_to(PROJECT_ROOT)) if path != PROJECT_ROOT else ".",
            "children": children
        }
    
    return build_tree(PROJECT_ROOT)


# ============================================
# Chat Endpoint
# ============================================

@app.post("/api/chat")
async def chat(request: ChatRequest):
    """Chat with the AI assistant"""
    try:
        from langchain_groq.chat_models import ChatGroq
        from agent.prompts import chat_prompt
        
        llm = ChatGroq(
            model=config.model.model_name,
            temperature=config.model.temperature,
        )
        
        prompt = chat_prompt(request.message, request.context)
        response = llm.invoke(prompt)
        
        return {
            "response": response.content,
            "conversation_id": request.conversation_id
        }
    
    except Exception as e:
        return {
            "response": f"I apologize, but I encountered an error: {str(e)}. Please try again.",
            "error": True
        }


# ============================================
# Configuration Endpoints
# ============================================

@app.get("/api/config")
async def get_configuration():
    """Get current configuration"""
    return config.model_dump()


@app.patch("/api/config")
async def update_configuration(update: ConfigUpdate):
    """Update a configuration value"""
    try:
        updated = update_config(**{update.key: update.value})
        return {"status": "updated", "config": updated.model_dump()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================
# WebSocket for Real-time Updates
# ============================================

class ConnectionManager:
    """Manage WebSocket connections"""
    
    def __init__(self):
        self.active_connections: list[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle different message types
            if message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            
            elif message.get("type") == "subscribe_build":
                build_id = message.get("build_id")
                if build_id in active_builds:
                    await websocket.send_json({
                        "type": "build_status",
                        "data": active_builds[build_id]
                    })
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ============================================
# Utility Functions
# ============================================

def get_file_purpose(path: str) -> str:
    """Infer file purpose from extension"""
    ext = path.split(".")[-1].lower()
    purposes = {
        "html": "HTML template",
        "css": "Stylesheet",
        "js": "JavaScript logic",
        "ts": "TypeScript module",
        "py": "Python module",
        "md": "Documentation",
        "json": "Configuration",
        "tsx": "React component (TypeScript)",
        "jsx": "React component",
        "vue": "Vue component",
        "svelte": "Svelte component",
        "yaml": "Configuration",
        "yml": "Configuration",
        "sql": "Database schema",
        "sh": "Shell script",
        "env": "Environment variables"
    }
    return purposes.get(ext, "Project file")


def get_language(path: str) -> str:
    """Get language identifier for syntax highlighting"""
    ext = path.split(".")[-1].lower()
    languages = {
        "html": "html",
        "css": "css",
        "js": "javascript",
        "ts": "typescript",
        "py": "python",
        "md": "markdown",
        "json": "json",
        "tsx": "tsx",
        "jsx": "jsx",
        "vue": "vue",
        "yaml": "yaml",
        "yml": "yaml",
        "sql": "sql",
        "sh": "bash",
    }
    return languages.get(ext, "plaintext")


# ============================================
# Static File Serving
# ============================================

frontend_path = Path(__file__).parent / "frontend"

if frontend_path.exists():
    @app.get("/")
    async def serve_frontend():
        """Serve the frontend application"""
        return FileResponse(str(frontend_path / "index.html"))
    
    @app.get("/styles.css")
    async def serve_styles():
        """Serve the CSS file"""
        return FileResponse(str(frontend_path / "styles.css"), media_type="text/css")
    
    @app.get("/app.js")
    async def serve_js():
        """Serve the JS file"""
        return FileResponse(str(frontend_path / "app.js"), media_type="application/javascript")
    
    # Mount static for additional assets
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")


# ============================================
# Entry Point
# ============================================

if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "="*60)
    print("🤖 Coder Buddy - AI Coding Assistant")
    print("="*60)
    print(f"\n🚀 Starting server...")
    print(f"📂 Project root: {PROJECT_ROOT}")
    print(f"🔧 Model: {config.model.model_name}")
    print(f"📡 API docs: http://localhost:{config.server.port}/docs")
    print(f"🌐 Frontend: http://localhost:{config.server.port}")
    print("\n" + "="*60 + "\n")
    
    uvicorn.run(
        app,
        host=config.server.host,
        port=config.server.port,
        log_level="info"
    )
