"""
Coder Buddy - Configuration Module
Centralized configuration for the entire application
"""

import os
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


class ModelConfig(BaseModel):
    """Configuration for LLM models"""
    provider: str = Field(default="groq", description="LLM provider (groq, openai, anthropic)")
    model_name: str = Field(default="openai/gpt-oss-120b", description="Model identifier")
    temperature: float = Field(default=0.7, ge=0, le=2, description="Sampling temperature")
    max_tokens: Optional[int] = Field(default=None, description="Maximum tokens to generate")
    

class ProjectConfig(BaseModel):
    """Configuration for project generation"""
    root_dir: Path = Field(
        default=Path.cwd() / "generated_project",
        description="Root directory for generated projects"
    )
    max_file_size_kb: int = Field(default=500, description="Maximum file size in KB")
    allowed_extensions: list[str] = Field(
        default=[
            ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".scss",
            ".json", ".yaml", ".yml", ".md", ".txt", ".sql", ".sh", ".env"
        ],
        description="Allowed file extensions"
    )


class AgentConfig(BaseModel):
    """Configuration for agent behavior"""
    debug_mode: bool = Field(default=False, description="Enable debug logging")
    verbose_mode: bool = Field(default=False, description="Enable verbose output")
    max_iterations: int = Field(default=50, description="Maximum agent iterations")
    recursion_limit: int = Field(default=100, description="LangGraph recursion limit")
    enable_code_review: bool = Field(default=True, description="Enable code review step")


class ServerConfig(BaseModel):
    """Configuration for the API server"""
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    cors_origins: list[str] = Field(default=["*"], description="CORS allowed origins")
    enable_docs: bool = Field(default=True, description="Enable API documentation")


class AppConfig(BaseModel):
    """Main application configuration"""
    model: ModelConfig = Field(default_factory=ModelConfig)
    project: ProjectConfig = Field(default_factory=ProjectConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)
    
    @classmethod
    def from_env(cls) -> "AppConfig":
        """Load configuration from environment variables"""
        return cls(
            model=ModelConfig(
                provider=os.getenv("LLM_PROVIDER", "groq"),
                model_name=os.getenv("LLM_MODEL", "openai/gpt-oss-120b"),
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            ),
            project=ProjectConfig(
                root_dir=Path(os.getenv("PROJECT_ROOT", str(Path.cwd() / "generated_project"))),
            ),
            agent=AgentConfig(
                debug_mode=os.getenv("DEBUG", "false").lower() == "true",
                verbose_mode=os.getenv("VERBOSE", "false").lower() == "true",
                max_iterations=int(os.getenv("MAX_ITERATIONS", "50")),
                enable_code_review=os.getenv("ENABLE_REVIEW", "true").lower() == "true",
            ),
            server=ServerConfig(
                host=os.getenv("SERVER_HOST", "0.0.0.0"),
                port=int(os.getenv("SERVER_PORT", "8000")),
            ),
        )


# Global configuration instance
config = AppConfig.from_env()


def get_config() -> AppConfig:
    """Get the current configuration"""
    return config


def update_config(**kwargs) -> AppConfig:
    """Update configuration values"""
    global config
    config_dict = config.model_dump()
    
    for key, value in kwargs.items():
        if "." in key:
            # Handle nested keys like "model.temperature"
            parts = key.split(".")
            target = config_dict
            for part in parts[:-1]:
                target = target[part]
            target[parts[-1]] = value
        else:
            config_dict[key] = value
    
    config = AppConfig(**config_dict)
    return config
