# Coder Buddy 🤖

An AI-powered coding assistant with a modern IDE interface. Build complete projects from natural language descriptions using a multi-agent architecture.

![Coder Buddy](https://img.shields.io/badge/version-2.0.0-blue)
![Python](https://img.shields.io/badge/python-3.10+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

## ✨ Features

- **🎯 Multi-Agent Architecture**: Specialized agents for planning, architecture, coding, and code review
- **💬 Natural Language to Code**: Describe what you want to build, and watch it come to life
- **📁 Full IDE Experience**: File explorer, code editor with syntax highlighting, and terminal
- **🔍 Code Review**: Automatic quality checks and suggestions
- **⚡ Real-time Updates**: WebSocket-based progress tracking
- **🎨 Modern UI**: Beautiful dark theme with glassmorphism effects

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     User Request                              │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│  🎯 Planner Agent                                             │
│  Converts requirements into a structured project plan         │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│  🏗️ Architect Agent                                          │
│  Breaks down the plan into implementation tasks               │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│  💻 Coder Agent                                               │
│  Implements each task using tools (read, write, search)       │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│  🔍 Reviewer Agent                                            │
│  Reviews code quality and provides feedback                   │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                     Generated Project                         │
└──────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- A Groq API key (get one at [groq.com](https://groq.com))

### Installation

1. **Clone the repository**
   ```bash
   cd codeAssistance
   ```

2. **Install dependencies**
   ```bash
   pip install -e .
   ```

3. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your GROQ_API_KEY
   ```

4. **Run the server**
   ```bash
   python server.py
   ```

5. **Open in browser**
   ```
   http://localhost:8000
   ```

## 📖 Usage

### Via Web Interface

1. Open http://localhost:8000 in your browser
2. Type a description of what you want to build in the chat
3. Watch as the AI plans, architects, and codes your project
4. View and edit generated files in the editor

### Via API

```python
import requests

# Start a build
response = requests.post("http://localhost:8000/api/build", json={
    "user_prompt": "Build a todo app with HTML, CSS, and JavaScript"
})

build_id = response.json()["build_id"]

# Check status
status = requests.get(f"http://localhost:8000/api/build/{build_id}/status")
print(status.json())
```

### Via CLI

```bash
python -m agent.graph "Build a calculator app"
```

## 🛠️ Configuration

Configure the application via environment variables or the settings panel:

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Your Groq API key | Required |
| `LLM_MODEL` | Model to use | `openai/gpt-oss-120b` |
| `LLM_TEMPERATURE` | Sampling temperature | `0.7` |
| `SERVER_PORT` | Server port | `8000` |
| `DEBUG` | Enable debug mode | `false` |
| `VERBOSE` | Enable verbose logging | `false` |
| `ENABLE_REVIEW` | Enable code review step | `true` |

## 📁 Project Structure

```
codeAssistance/
├── agent/
│   ├── config.py      # Configuration management
│   ├── graph.py       # LangGraph agent workflow
│   ├── prompts.py     # Agent prompts
│   ├── states.py      # State definitions
│   └── tool.py        # Agent tools (file operations, etc.)
├── frontend/
│   ├── index.html     # Main HTML
│   ├── styles.css     # Styling
│   └── app.js         # Frontend logic
├── generated_project/ # Output directory for generated projects
├── server.py          # FastAPI backend
├── pyproject.toml     # Project dependencies
└── README.md          # This file
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/info` | System information |
| POST | `/api/build` | Start a new build (async) |
| POST | `/api/build/sync` | Start a build (sync) |
| GET | `/api/build/{id}/status` | Get build status |
| GET | `/api/files` | List all project files |
| GET | `/api/files/{path}` | Get file contents |
| PUT | `/api/files/{path}` | Save file contents |
| DELETE | `/api/files/{path}` | Delete a file |
| POST | `/api/chat` | Chat with AI |
| GET | `/api/config` | Get configuration |
| PATCH | `/api/config` | Update configuration |

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `⌘/Ctrl + S` | Save current file |
| `⌘/Ctrl + P` | Focus chat input |
| `⌘/Ctrl + `` | Toggle terminal |
| `⌘/Ctrl + B` | Toggle sidebar |
| `Escape` | Close modals |

## 🧪 Development

### Running Tests
```bash
pytest tests/
```

### Enabling Debug Mode
```bash
DEBUG=true python server.py
```

### Using a Different Model
```bash
LLM_MODEL=llama3-70b-8192 python server.py
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- [LangChain](https://langchain.com/) - LLM framework
- [LangGraph](https://github.com/langchain-ai/langgraph) - Agent orchestration
- [Groq](https://groq.com/) - Fast LLM inference
- [FastAPI](https://fastapi.tiangolo.com/) - Backend framework
