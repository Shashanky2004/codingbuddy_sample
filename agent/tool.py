"""
Coder Buddy - Enhanced Developer Tools
Comprehensive tools for file operations, code search, and shell commands
"""

import os
import re
import pathlib
import subprocess
import json
from typing import Optional, Tuple, List
from datetime import datetime

from langchain_core.tools import tool

from agent.config import get_config

# Get project root from config
def get_project_root() -> pathlib.Path:
    """Get the project root directory"""
    return get_config().project.root_dir


# ============================================
# Path Security
# ============================================

def safe_path(path: str) -> pathlib.Path:
    """
    Resolve a path safely within the project root.
    Prevents directory traversal attacks.
    """
    project_root = get_project_root()
    
    # Resolve the full path
    full_path = (project_root / path).resolve()
    
    # Security check - must be within project root
    try:
        full_path.relative_to(project_root.resolve())
    except ValueError:
        raise ValueError(f"Access denied: Path '{path}' is outside project root")
    
    return full_path


def is_allowed_extension(path: str) -> bool:
    """Check if the file extension is allowed"""
    ext = pathlib.Path(path).suffix.lower()
    allowed = get_config().project.allowed_extensions
    return ext in allowed or ext == ""  # Allow no extension for files like LICENSE


# ============================================
# File Operations
# ============================================

@tool
def write_file(path: str, content: str) -> str:
    """
    Write content to a file at the specified path.
    Creates parent directories if they don't exist.
    
    Args:
        path: Relative path within the project (e.g., 'src/main.py')
        content: Complete file content to write
    
    Returns:
        Success message with the file path
    """
    try:
        full_path = safe_path(path)
        
        # Validate extension
        if not is_allowed_extension(path):
            return f"ERROR: File extension not allowed for '{path}'"
        
        # Check file size limit
        max_size = get_config().project.max_file_size_kb * 1024
        if len(content.encode('utf-8')) > max_size:
            return f"ERROR: Content exceeds maximum file size of {get_config().project.max_file_size_kb}KB"
        
        # Create parent directories
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write the file
        full_path.write_text(content, encoding='utf-8')
        
        return f"SUCCESS: Wrote {len(content)} bytes to '{path}'"
    
    except ValueError as e:
        return f"ERROR: {str(e)}"
    except Exception as e:
        return f"ERROR: Failed to write file: {str(e)}"


@tool
def read_file(path: str) -> str:
    """
    Read the contents of a file.
    
    Args:
        path: Relative path within the project
    
    Returns:
        File contents or error message
    """
    try:
        full_path = safe_path(path)
        
        if not full_path.exists():
            return ""  # Return empty for non-existent files (allows checking)
        
        if not full_path.is_file():
            return f"ERROR: '{path}' is not a file"
        
        content = full_path.read_text(encoding='utf-8')
        return content
    
    except ValueError as e:
        return f"ERROR: {str(e)}"
    except Exception as e:
        return f"ERROR: Failed to read file: {str(e)}"


@tool
def delete_file(path: str) -> str:
    """
    Delete a file from the project.
    
    Args:
        path: Relative path to the file to delete
    
    Returns:
        Success or error message
    """
    try:
        full_path = safe_path(path)
        
        if not full_path.exists():
            return f"ERROR: File '{path}' does not exist"
        
        if not full_path.is_file():
            return f"ERROR: '{path}' is not a file"
        
        full_path.unlink()
        return f"SUCCESS: Deleted '{path}'"
    
    except ValueError as e:
        return f"ERROR: {str(e)}"
    except Exception as e:
        return f"ERROR: Failed to delete file: {str(e)}"


@tool
def create_directory(path: str) -> str:
    """
    Create a directory (and parent directories if needed).
    
    Args:
        path: Relative path for the directory
    
    Returns:
        Success or error message
    """
    try:
        full_path = safe_path(path)
        full_path.mkdir(parents=True, exist_ok=True)
        return f"SUCCESS: Created directory '{path}'"
    
    except ValueError as e:
        return f"ERROR: {str(e)}"
    except Exception as e:
        return f"ERROR: Failed to create directory: {str(e)}"


@tool
def list_files(directory: str = ".") -> str:
    """
    List all files in a directory (recursively).
    
    Args:
        directory: Relative path to the directory (default: project root)
    
    Returns:
        Formatted list of files with their sizes
    """
    try:
        full_path = safe_path(directory)
        
        if not full_path.exists():
            return f"ERROR: Directory '{directory}' does not exist"
        
        if not full_path.is_dir():
            return f"ERROR: '{directory}' is not a directory"
        
        files = []
        project_root = get_project_root()
        
        for file_path in full_path.rglob("*"):
            if file_path.is_file():
                rel_path = file_path.relative_to(project_root)
                size = file_path.stat().st_size
                size_str = format_file_size(size)
                files.append(f"{rel_path} ({size_str})")
        
        if not files:
            return "No files found."
        
        return "\n".join(sorted(files))
    
    except ValueError as e:
        return f"ERROR: {str(e)}"
    except Exception as e:
        return f"ERROR: Failed to list files: {str(e)}"


@tool
def get_current_directory() -> str:
    """
    Get the current project root directory path.
    
    Returns:
        Absolute path to the project root
    """
    return str(get_project_root())


@tool
def file_exists(path: str) -> str:
    """
    Check if a file exists.
    
    Args:
        path: Relative path to check
    
    Returns:
        'true' or 'false'
    """
    try:
        full_path = safe_path(path)
        return "true" if full_path.exists() and full_path.is_file() else "false"
    except:
        return "false"


# ============================================
# Code Search Tools
# ============================================

@tool
def search_in_files(query: str, file_pattern: str = "*") -> str:
    """
    Search for a pattern in project files.
    
    Args:
        query: Text or regex pattern to search for
        file_pattern: Glob pattern for files to search (default: all files)
    
    Returns:
        Matching lines with file paths and line numbers
    """
    try:
        project_root = get_project_root()
        results = []
        
        for file_path in project_root.rglob(file_pattern):
            if not file_path.is_file():
                continue
            
            # Skip binary files
            try:
                content = file_path.read_text(encoding='utf-8')
            except:
                continue
            
            for line_num, line in enumerate(content.split('\n'), 1):
                if query.lower() in line.lower():
                    rel_path = file_path.relative_to(project_root)
                    results.append(f"{rel_path}:{line_num}: {line.strip()}")
        
        if not results:
            return f"No matches found for '{query}'"
        
        return "\n".join(results[:50])  # Limit results
    
    except Exception as e:
        return f"ERROR: Search failed: {str(e)}"


@tool
def find_function_definition(function_name: str, file_pattern: str = "*.py") -> str:
    """
    Find where a function is defined in the codebase.
    
    Args:
        function_name: Name of the function to find
        file_pattern: Glob pattern for files to search
    
    Returns:
        File path and line number of the definition
    """
    try:
        project_root = get_project_root()
        results = []
        
        # Patterns for common languages
        patterns = [
            rf"def\s+{function_name}\s*\(",  # Python
            rf"function\s+{function_name}\s*\(",  # JavaScript
            rf"const\s+{function_name}\s*=\s*\(",  # Arrow function
            rf"{function_name}\s*:\s*function",  # Object method
        ]
        
        for file_path in project_root.rglob(file_pattern):
            if not file_path.is_file():
                continue
            
            try:
                content = file_path.read_text(encoding='utf-8')
            except:
                continue
            
            for line_num, line in enumerate(content.split('\n'), 1):
                for pattern in patterns:
                    if re.search(pattern, line):
                        rel_path = file_path.relative_to(project_root)
                        results.append(f"{rel_path}:{line_num}: {line.strip()}")
                        break
        
        if not results:
            return f"Function '{function_name}' not found"
        
        return "\n".join(results)
    
    except Exception as e:
        return f"ERROR: Search failed: {str(e)}"


# ============================================
# Shell Command Tools
# ============================================

@tool
def run_command(cmd: str, timeout: int = 30) -> str:
    """
    Run a shell command in the project directory.
    USE SPARINGLY - only for essential operations like npm install.
    
    Args:
        cmd: Command to execute
        timeout: Maximum seconds to wait (default: 30)
    
    Returns:
        Command output or error message
    """
    # Safety checks - block dangerous commands
    dangerous_patterns = [
        r'\brm\s+-rf',
        r'\bsudo\b',
        r'\bdd\b',
        r'>\s*/dev/',
        r'\|.*\bsh\b',
        r'\bcurl\b.*\|\s*\bsh\b',
    ]
    
    for pattern in dangerous_patterns:
        if re.search(pattern, cmd, re.IGNORECASE):
            return f"ERROR: Command blocked for safety: '{cmd}'"
    
    try:
        project_root = get_project_root()
        project_root.mkdir(parents=True, exist_ok=True)
        
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        output = ""
        if result.stdout:
            output += f"STDOUT:\n{result.stdout}\n"
        if result.stderr:
            output += f"STDERR:\n{result.stderr}\n"
        
        output += f"Exit code: {result.returncode}"
        
        return output
    
    except subprocess.TimeoutExpired:
        return f"ERROR: Command timed out after {timeout} seconds"
    except Exception as e:
        return f"ERROR: Command failed: {str(e)}"


# ============================================
# Project Info Tools
# ============================================

@tool
def get_project_structure() -> str:
    """
    Get a tree-like view of the project structure.
    
    Returns:
        Formatted project tree
    """
    try:
        project_root = get_project_root()
        
        if not project_root.exists():
            return "Project directory does not exist yet."
        
        lines = [str(project_root.name) + "/"]
        
        def add_tree(path: pathlib.Path, prefix: str = ""):
            items = sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name))
            
            for i, item in enumerate(items):
                is_last = i == len(items) - 1
                connector = "└── " if is_last else "├── "
                
                if item.is_file():
                    lines.append(f"{prefix}{connector}{item.name}")
                else:
                    lines.append(f"{prefix}{connector}{item.name}/")
                    new_prefix = prefix + ("    " if is_last else "│   ")
                    add_tree(item, new_prefix)
        
        add_tree(project_root)
        return "\n".join(lines)
    
    except Exception as e:
        return f"ERROR: {str(e)}"


@tool
def get_file_info(path: str) -> str:
    """
    Get detailed information about a file.
    
    Args:
        path: Relative path to the file
    
    Returns:
        JSON with file metadata
    """
    try:
        full_path = safe_path(path)
        
        if not full_path.exists():
            return f"ERROR: File '{path}' does not exist"
        
        stat = full_path.stat()
        
        info = {
            "path": path,
            "size_bytes": stat.st_size,
            "size_formatted": format_file_size(stat.st_size),
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "is_file": full_path.is_file(),
            "extension": full_path.suffix,
        }
        
        # Count lines for text files
        if full_path.is_file():
            try:
                content = full_path.read_text(encoding='utf-8')
                info["lines"] = len(content.split('\n'))
                info["characters"] = len(content)
            except:
                pass
        
        return json.dumps(info, indent=2)
    
    except ValueError as e:
        return f"ERROR: {str(e)}"
    except Exception as e:
        return f"ERROR: {str(e)}"


# ============================================
# Helper Functions
# ============================================

def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.1f}{unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f}TB"


def init_project_root() -> str:
    """Initialize the project root directory"""
    project_root = get_project_root()
    project_root.mkdir(parents=True, exist_ok=True)
    return str(project_root)


def get_all_tools() -> list:
    """Get all available tools as a list"""
    return [
        write_file,
        read_file,
        delete_file,
        create_directory,
        list_files,
        get_current_directory,
        file_exists,
        search_in_files,
        find_function_definition,
        run_command,
        get_project_structure,
        get_file_info,
    ]


def get_coding_tools() -> list:
    """Get tools suitable for the coder agent"""
    return [
        write_file,
        read_file,
        list_files,
        get_current_directory,
        file_exists,
        search_in_files,
        get_project_structure,
    ]