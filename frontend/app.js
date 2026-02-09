/**
 * Coder Buddy - Enhanced Frontend Application
 * AI-powered coding assistant with full IDE capabilities
 */

// ============================================
// Configuration & State
// ============================================

const CONFIG = {
    apiEndpoint: localStorage.getItem('apiEndpoint') || 'http://localhost:8000',
    wsEndpoint: null,
    refreshInterval: 5000,
};

const state = {
    isProcessing: false,
    currentFile: null,
    openTabs: new Map(),
    projectFiles: [],
    terminalHistory: [],
    terminalHistoryIndex: -1,
    settings: {
        fontSize: parseInt(localStorage.getItem('fontSize')) || 14,
        tabSize: parseInt(localStorage.getItem('tabSize')) || 4,
        wordWrap: localStorage.getItem('wordWrap') === 'true',
        showLineNumbers: localStorage.getItem('showLineNumbers') !== 'false',
        darkMode: localStorage.getItem('darkMode') !== 'false',
        temperature: parseFloat(localStorage.getItem('temperature')) || 0.7,
        enableReview: localStorage.getItem('enableReview') !== 'false',
    },
    activeBuildId: null,
    ws: null,
};

// ============================================
// DOM Elements
// ============================================

const elements = {
    // Chat
    chatMessages: document.getElementById('chatMessages'),
    chatInput: document.getElementById('chatInput'),
    sendBtn: document.getElementById('sendBtn'),
    clearChatBtn: document.getElementById('clearChatBtn'),
    typingIndicator: document.getElementById('typingIndicator'),

    // Editor
    editorTabs: document.getElementById('editorTabs'),
    editorContent: document.getElementById('editorContent'),
    welcomeScreen: document.getElementById('welcomeScreen'),
    codeEditor: document.getElementById('codeEditor'),
    codeTextarea: document.getElementById('codeTextarea'),
    lineNumbers: document.getElementById('lineNumbers'),
    cursorPosition: document.getElementById('cursorPosition'),
    fileType: document.getElementById('fileType'),
    fileSize: document.getElementById('fileSize'),
    connectionStatus: document.getElementById('connectionStatus'),

    // Terminal
    terminalPanel: document.getElementById('terminalPanel'),
    terminalOutput: document.getElementById('terminalOutput'),
    terminalInput: document.getElementById('terminalInput'),
    toggleTerminalBtn: document.getElementById('toggleTerminalBtn'),
    closeTerminalBtn: document.getElementById('closeTerminalBtn'),

    // File explorer
    sidebar: document.getElementById('sidebar'),
    projectFiles: document.getElementById('projectFiles'),
    refreshFilesBtn: document.getElementById('refreshFilesBtn'),
    newFileBtn: document.getElementById('newFileBtn'),

    // Header
    newProjectBtn: document.getElementById('newProjectBtn'),
    settingsBtn: document.getElementById('settingsBtn'),

    // Welcome
    startNewProject: document.getElementById('startNewProject'),
    viewApiDocs: document.getElementById('viewApiDocs'),

    // Modals
    progressModal: document.getElementById('progressModal'),
    progressSubtitle: document.getElementById('progressSubtitle'),
    progressSteps: document.getElementById('progressSteps'),
    progressBar: document.getElementById('progressBar'),
    cancelBuildBtn: document.getElementById('cancelBuildBtn'),

    settingsModal: document.getElementById('settingsModal'),
    closeSettingsBtn: document.getElementById('closeSettingsBtn'),
    cancelSettingsBtn: document.getElementById('cancelSettingsBtn'),
    saveSettingsBtn: document.getElementById('saveSettingsBtn'),

    // Settings inputs
    apiEndpointInput: document.getElementById('apiEndpoint'),
    fontSizeSelect: document.getElementById('fontSize'),
    tabSizeSelect: document.getElementById('tabSize'),
    wordWrapCheckbox: document.getElementById('wordWrap'),
    showLineNumbersCheckbox: document.getElementById('showLineNumbers'),
    darkModeCheckbox: document.getElementById('darkMode'),
    modelNameSelect: document.getElementById('modelName'),
    temperatureRange: document.getElementById('temperature'),
    tempValue: document.getElementById('tempValue'),
    enableReviewCheckbox: document.getElementById('enableReview'),

    // Toast
    toastContainer: document.getElementById('toastContainer'),

    // Resize handles
    sidebarResize: document.getElementById('sidebarResize'),
    chatResize: document.getElementById('chatResize'),
};

// ============================================
// Initialization
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

function initializeApp() {
    // Load settings
    loadSettings();

    // Apply settings
    applySettings();

    // Setup event listeners
    setupEventListeners();

    // Check backend connection
    checkConnection();

    // Load project files
    loadProjectFiles();

    // Setup WebSocket
    setupWebSocket();

    // Setup keyboard shortcuts
    setupKeyboardShortcuts();

    console.log('🤖 Coder Buddy initialized');
}

// ============================================
// Event Listeners
// ============================================

function setupEventListeners() {
    // Chat
    elements.sendBtn.addEventListener('click', handleSendMessage);
    elements.chatInput.addEventListener('keydown', handleChatKeydown);
    elements.chatInput.addEventListener('input', autoResizeTextarea);
    elements.clearChatBtn.addEventListener('click', clearChat);

    // Editor
    elements.codeTextarea.addEventListener('input', handleEditorInput);
    elements.codeTextarea.addEventListener('keydown', handleEditorKeydown);
    elements.codeTextarea.addEventListener('scroll', syncLineNumbers);
    elements.codeTextarea.addEventListener('click', updateCursorPosition);
    elements.codeTextarea.addEventListener('keyup', updateCursorPosition);

    // Terminal
    elements.toggleTerminalBtn.addEventListener('click', toggleTerminal);
    elements.closeTerminalBtn.addEventListener('click', toggleTerminal);
    elements.terminalInput.addEventListener('keydown', handleTerminalInput);

    // File explorer
    elements.refreshFilesBtn.addEventListener('click', loadProjectFiles);
    elements.newFileBtn.addEventListener('click', createNewFile);

    // Header buttons
    elements.newProjectBtn.addEventListener('click', focusChatInput);
    elements.settingsBtn.addEventListener('click', openSettings);

    // Welcome actions
    elements.startNewProject.addEventListener('click', focusChatInput);
    elements.viewApiDocs.addEventListener('click', () => window.open('/docs', '_blank'));

    // Progress modal
    elements.cancelBuildBtn.addEventListener('click', cancelBuild);

    // Settings modal
    elements.closeSettingsBtn.addEventListener('click', closeSettings);
    elements.cancelSettingsBtn.addEventListener('click', closeSettings);
    elements.saveSettingsBtn.addEventListener('click', saveSettings);
    elements.temperatureRange.addEventListener('input', (e) => {
        elements.tempValue.textContent = e.target.value;
    });

    // Settings tabs
    document.querySelectorAll('.settings-tab').forEach(tab => {
        tab.addEventListener('click', () => switchSettingsTab(tab.dataset.tab));
    });

    // Resize handles
    setupResizeHandles();

    // Close modals on overlay click
    document.querySelectorAll('.modal-overlay').forEach(overlay => {
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) {
                overlay.classList.add('hidden');
            }
        });
    });
}

// ============================================
// Chat Functionality
// ============================================

function handleChatKeydown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleSendMessage();
    }
}

async function handleSendMessage() {
    const message = elements.chatInput.value.trim();
    if (!message || state.isProcessing) return;

    addMessage(message, 'user');
    elements.chatInput.value = '';
    autoResizeTextarea();

    state.isProcessing = true;
    elements.sendBtn.disabled = true;
    showTypingIndicator();

    try {
        if (isProjectRequest(message)) {
            showProgressModal();
            await processProjectRequest(message);
        } else {
            await processRegularChat(message);
        }
    } catch (error) {
        console.error('Error processing message:', error);
        addMessage(`Sorry, there was an error: ${error.message}. Please check if the backend is running.`, 'assistant');
        showToast('Error', error.message, 'error');
    } finally {
        state.isProcessing = false;
        elements.sendBtn.disabled = false;
        hideTypingIndicator();
        hideProgressModal();
    }
}

function isProjectRequest(message) {
    const keywords = ['build', 'create', 'make', 'develop', 'generate', 'code', 'app', 'website', 'project'];
    const lowerMessage = message.toLowerCase();
    return keywords.some(keyword => lowerMessage.includes(keyword));
}

async function processProjectRequest(message) {
    updateProgressStep('plan', 'active');
    updateProgressSubtitle('Planning your project...');
    updateProgressBar(5);

    try {
        const response = await fetch(`${CONFIG.apiEndpoint}/api/build`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_prompt: message })
        });

        if (!response.ok) {
            throw new Error('Backend not available');
        }

        const result = await response.json();
        state.activeBuildId = result.build_id;

        // Poll for build status
        await pollBuildStatus(result.build_id);

    } catch (error) {
        console.log('Backend unavailable, running demo mode');
        await simulateDemoProject(message);
    }
}

async function pollBuildStatus(buildId) {
    const maxAttempts = 120;
    let attempts = 0;

    while (attempts < maxAttempts) {
        try {
            const response = await fetch(`${CONFIG.apiEndpoint}/api/build/${buildId}/status`);
            const status = await response.json();

            updateBuildProgress(status);

            if (status.status === 'completed') {
                await handleBuildComplete(status);
                return;
            } else if (status.status === 'failed' || status.status === 'error') {
                const errorMsg = status.error || status.error_message || 'Build failed due to an unknown error';
                throw new Error(errorMsg);
            }

            await sleep(1000);
            attempts++;
        } catch (error) {
            // Show user-friendly error message
            hideProgressModal();
            addMessage(`❌ **Build Failed**\n\n${error.message}\n\n💡 **Suggestions:**\n- Try simplifying your request\n- Check if the backend is running properly\n- Review the terminal logs for details`, 'assistant');
            showToast('Build Failed', error.message, 'error');
            throw error;
        }
    }

    throw new Error('Build timed out after 2 minutes');
}

function updateBuildProgress(status) {
    const agentProgress = {
        'planner': { step: 'plan', progress: 20 },
        'architect': { step: 'architect', progress: 40 },
        'coder': { step: 'code', progress: 70 },
        'reviewer': { step: 'review', progress: 90 },
    };

    const current = agentProgress[status.current_agent];
    if (current) {
        updateProgressStep(current.step, 'active');
        updateProgressBar(current.progress);
        updateProgressSubtitle(`${status.current_agent.charAt(0).toUpperCase() + status.current_agent.slice(1)} is working...`);
    }
}

async function handleBuildComplete(status) {
    updateProgressStep('review', 'complete');
    updateProgressBar(100);
    updateProgressSubtitle('Project completed!');

    await sleep(500);

    const result = status.result;
    if (result && result.files_created) {
        await loadProjectFiles();

        // Open the first file
        if (result.files_created.length > 0) {
            await openFile(result.files_created[0]);
        }
    }

    addMessage(formatProjectResponse(result), 'assistant');
    showToast('Success', 'Project generated successfully!', 'success');
}

async function simulateDemoProject(message) {
    // Simulate progress for demo mode
    const steps = [
        { step: 'plan', subtitle: 'Analyzing your request...', progress: 15, delay: 800 },
        { step: 'plan', subtitle: 'Creating project plan...', progress: 25, delay: 600 },
        { step: 'architect', subtitle: 'Designing architecture...', progress: 40, delay: 700 },
        { step: 'architect', subtitle: 'Planning file structure...', progress: 55, delay: 500 },
        { step: 'code', subtitle: 'Writing code...', progress: 70, delay: 1000 },
        { step: 'code', subtitle: 'Implementing features...', progress: 85, delay: 800 },
        { step: 'review', subtitle: 'Reviewing code quality...', progress: 95, delay: 600 },
        { step: 'review', subtitle: 'Completing...', progress: 100, delay: 400 },
    ];

    for (const s of steps) {
        updateProgressStep(s.step, 'active');
        updateProgressSubtitle(s.subtitle);
        updateProgressBar(s.progress);
        await sleep(s.delay);
    }

    // Create demo files
    const demoFiles = generateDemoFiles(message);
    state.projectFiles = demoFiles;
    renderProjectFiles(demoFiles);

    addMessage(formatDemoResponse(message, demoFiles), 'assistant');
    showToast('Demo Mode', 'Project simulated - backend not connected', 'warning');
}

function generateDemoFiles(message) {
    const projectName = message.toLowerCase().includes('todo') ? 'todo-app' : 'my-project';

    return [
        { path: 'index.html', purpose: 'Main HTML page' },
        { path: 'styles.css', purpose: 'Stylesheet' },
        { path: 'app.js', purpose: 'Main application logic' },
        { path: 'README.md', purpose: 'Project documentation' },
    ];
}

async function processRegularChat(message) {
    try {
        const response = await fetch(`${CONFIG.apiEndpoint}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                context: state.currentFile ? `Currently editing: ${state.currentFile}` : null
            })
        });

        if (!response.ok) {
            throw new Error('Chat request failed');
        }

        const result = await response.json();
        addMessage(result.response, 'assistant');
    } catch (error) {
        addMessage(`I can help you with that! Try describing what you'd like to build, and I'll generate the code for you.`, 'assistant');
    }
}

function addMessage(content, role) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const avatarIcon = role === 'user'
        ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>'
        : '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2a2 2 0 0 1 2 2c0 .74-.4 1.39-1 1.73V7h1a7 7 0 0 1 7 7h1a1 1 0 0 1 1 1v3a1 1 0 0 1-1 1h-1v1a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-1H2a1 1 0 0 1-1-1v-3a1 1 0 0 1 1-1h1a7 7 0 0 1 7-7h1V5.73c-.6-.34-1-.99-1-1.73a2 2 0 0 1 2-2"/></svg>';

    messageDiv.innerHTML = `
        <div class="message-avatar">${avatarIcon}</div>
        <div class="message-content">${formatMessageContent(content)}</div>
    `;

    elements.chatMessages.appendChild(messageDiv);
    elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

function formatMessageContent(content) {
    // Convert markdown-like syntax
    let formatted = content
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/\n/g, '<br>')
        .replace(/^- (.+)$/gm, '<li>$1</li>');

    // Wrap consecutive list items
    if (formatted.includes('<li>')) {
        formatted = formatted.replace(/(<li>.*<\/li>)+/g, '<ul>$&</ul>');
    }

    return formatted;
}

function formatProjectResponse(result) {
    if (!result || !result.plan) {
        return 'Project generated! Check the file explorer to see your files.';
    }

    const plan = result.plan;
    return `
✅ **Project "${plan.name}" generated successfully!**

📝 ${plan.description}

🛠️ **Tech Stack:** ${plan.techstack}

📁 **Files Created:**
${result.files_created.map(f => `- ${f}`).join('\n')}

The files are ready in the explorer. Click on any file to view and edit it!
    `.trim();
}

function formatDemoResponse(message, files) {
    return `
🎨 **Demo Project Created!**

I've simulated creating a project based on your request. In demo mode, I've created placeholder files to show you how the interface works.

📁 **Files:**
${files.map(f => `- \`${f.path}\` - ${f.purpose}`).join('\n')}

💡 **Tip:** Connect to the backend server to generate real code!

Run: \`python server.py\` and try again.
    `.trim();
}

function clearChat() {
    elements.chatMessages.innerHTML = '';
    addMessage(`Chat cleared. What would you like to build?`, 'assistant');
}

function showTypingIndicator() {
    elements.typingIndicator.classList.remove('hidden');
}

function hideTypingIndicator() {
    elements.typingIndicator.classList.add('hidden');
}

// ============================================
// File Explorer
// ============================================

async function loadProjectFiles() {
    try {
        const response = await fetch(`${CONFIG.apiEndpoint}/api/files`);
        if (!response.ok) throw new Error('Failed to load files');

        const files = await response.json();
        state.projectFiles = files;
        renderProjectFiles(files);
    } catch (error) {
        console.log('Could not load files:', error.message);
        renderProjectFiles([]);
    }
}

function renderProjectFiles(files) {
    if (!files || files.length === 0) {
        elements.projectFiles.innerHTML = `
            <div class="empty-state">
                <p>No files yet</p>
                <small>Start a project to generate files</small>
            </div>
        `;
        return;
    }

    // Build file tree
    const tree = buildFileTree(files);
    elements.projectFiles.innerHTML = renderTreeItems(tree);

    // Add click handlers
    document.querySelectorAll('.tree-item.file').forEach(item => {
        item.addEventListener('click', () => openFile(item.dataset.path));
    });

    document.querySelectorAll('.tree-item.folder > .tree-item-content').forEach(item => {
        item.addEventListener('click', () => {
            item.parentElement.classList.toggle('open');
        });
    });
}

function buildFileTree(files) {
    const tree = {};

    files.forEach(file => {
        const parts = file.path.split('/');
        let current = tree;

        parts.forEach((part, i) => {
            if (i === parts.length - 1) {
                current[part] = { ...file, isFile: true };
            } else {
                if (!current[part]) {
                    current[part] = { isFolder: true, children: {} };
                }
                current = current[part].children;
            }
        });
    });

    return tree;
}

function renderTreeItems(tree, indent = 0) {
    let html = '';

    // Sort: folders first, then files
    const entries = Object.entries(tree).sort(([, a], [, b]) => {
        if (a.isFolder && !b.isFolder) return -1;
        if (!a.isFolder && b.isFolder) return 1;
        return 0;
    });

    for (const [name, item] of entries) {
        if (item.isFile) {
            const ext = name.split('.').pop();
            const icon = getFileIcon(ext);
            html += `
                <div class="tree-item file" data-path="${item.path}">
                    <div class="tree-item-content">
                        ${icon}
                        <span>${name}</span>
                    </div>
                </div>
            `;
        } else if (item.isFolder) {
            html += `
                <div class="tree-item folder">
                    <div class="tree-item-content">
                        <svg class="folder-icon" width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
                        </svg>
                        <span>${name}</span>
                    </div>
                    <div class="tree-children">
                        ${renderTreeItems(item.children, indent + 1)}
                    </div>
                </div>
            `;
        }
    }

    return html;
}

function getFileIcon(ext) {
    const icons = {
        html: '<svg class="file-icon html" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
        css: '<svg class="file-icon css" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
        js: '<svg class="file-icon js" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
        py: '<svg class="file-icon py" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
        md: '<svg class="file-icon md" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
    };

    return icons[ext] || '<svg class="file-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>';
}

async function openFile(path) {
    try {
        const response = await fetch(`${CONFIG.apiEndpoint}/api/files/${encodeURIComponent(path)}`);
        if (!response.ok) throw new Error('Failed to load file');

        const file = await response.json();

        // Update state
        state.currentFile = path;

        // Add/update tab
        addTab(path);

        // Show editor
        elements.welcomeScreen.classList.add('hidden');
        elements.codeEditor.classList.remove('hidden');

        // Set content
        elements.codeTextarea.value = file.content;
        updateLineNumbers();
        updateCursorPosition();
        updateFileInfo(path, file.content.length);

        // Highlight in file tree
        document.querySelectorAll('.tree-item.selected').forEach(el => el.classList.remove('selected'));
        document.querySelector(`.tree-item[data-path="${path}"]`)?.classList.add('selected');

    } catch (error) {
        showToast('Error', `Could not open file: ${error.message}`, 'error');
    }
}

function createNewFile() {
    const name = prompt('Enter file name (with extension):');
    if (!name) return;

    // Create empty file
    state.currentFile = name;
    addTab(name);

    elements.welcomeScreen.classList.add('hidden');
    elements.codeEditor.classList.remove('hidden');
    elements.codeTextarea.value = '';
    updateLineNumbers();
}

async function saveCurrentFile() {
    if (!state.currentFile) return;

    const content = elements.codeTextarea.value;

    try {
        const response = await fetch(`${CONFIG.apiEndpoint}/api/files/${encodeURIComponent(state.currentFile)}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content })
        });

        if (!response.ok) throw new Error('Failed to save file');

        showToast('Saved', `${state.currentFile} saved successfully`, 'success');

        // Update tab to remove unsaved indicator
        const tab = document.querySelector(`.tab[data-file="${state.currentFile}"]`);
        if (tab) tab.classList.remove('unsaved');

    } catch (error) {
        showToast('Error', `Could not save file: ${error.message}`, 'error');
    }
}

// ============================================
// Editor
// ============================================

function addTab(path) {
    const existingTab = document.querySelector(`.tab[data-file="${path}"]`);
    if (existingTab) {
        setActiveTab(existingTab);
        return;
    }

    // Remove welcome tab if present
    const welcomeTab = document.querySelector('.tab[data-file="welcome"]');
    if (welcomeTab) welcomeTab.remove();

    const tab = document.createElement('div');
    tab.className = 'tab';
    tab.dataset.file = path;

    const name = path.split('/').pop();
    tab.innerHTML = `
        <span class="tab-name">${name}</span>
        <span class="tab-close">×</span>
    `;

    tab.querySelector('.tab-name').addEventListener('click', () => openFile(path));
    tab.querySelector('.tab-close').addEventListener('click', (e) => {
        e.stopPropagation();
        closeTab(path);
    });

    elements.editorTabs.appendChild(tab);
    setActiveTab(tab);
}

function setActiveTab(tab) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');
}

function closeTab(path) {
    const tab = document.querySelector(`.tab[data-file="${path}"]`);
    if (!tab) return;

    const tabs = document.querySelectorAll('.tab');
    const tabIndex = Array.from(tabs).indexOf(tab);

    tab.remove();

    // Switch to another tab or show welcome
    if (tabs.length <= 1) {
        showWelcome();
    } else if (state.currentFile === path) {
        const nextTab = tabs[tabIndex - 1] || tabs[tabIndex + 1];
        if (nextTab) {
            const nextPath = nextTab.dataset.file;
            if (nextPath === 'welcome') {
                showWelcome();
            } else {
                openFile(nextPath);
            }
        }
    }
}

function showWelcome() {
    elements.codeEditor.classList.add('hidden');
    elements.welcomeScreen.classList.remove('hidden');
    state.currentFile = null;

    // Add welcome tab back
    const welcomeTab = document.createElement('div');
    welcomeTab.className = 'tab active';
    welcomeTab.dataset.file = 'welcome';
    welcomeTab.innerHTML = '<span class="tab-name">Welcome</span>';
    elements.editorTabs.innerHTML = '';
    elements.editorTabs.appendChild(welcomeTab);
}

function handleEditorInput() {
    updateLineNumbers();

    // Mark tab as unsaved
    const tab = document.querySelector(`.tab[data-file="${state.currentFile}"]`);
    if (tab) tab.classList.add('unsaved');
}

function handleEditorKeydown(e) {
    // Handle Tab key
    if (e.key === 'Tab') {
        e.preventDefault();
        const start = e.target.selectionStart;
        const end = e.target.selectionEnd;
        const spaces = ' '.repeat(state.settings.tabSize);

        e.target.value = e.target.value.substring(0, start) + spaces + e.target.value.substring(end);
        e.target.selectionStart = e.target.selectionEnd = start + state.settings.tabSize;

        handleEditorInput();
    }
}

function updateLineNumbers() {
    const lines = elements.codeTextarea.value.split('\n').length;
    let lineNumbersHtml = '';

    for (let i = 1; i <= lines; i++) {
        lineNumbersHtml += i + '\n';
    }

    elements.lineNumbers.textContent = lineNumbersHtml;
}

function syncLineNumbers() {
    elements.lineNumbers.scrollTop = elements.codeTextarea.scrollTop;
}

function updateCursorPosition() {
    const textarea = elements.codeTextarea;
    const text = textarea.value.substring(0, textarea.selectionStart);
    const lines = text.split('\n');
    const line = lines.length;
    const col = lines[lines.length - 1].length + 1;

    elements.cursorPosition.textContent = `Ln ${line}, Col ${col}`;
}

function updateFileInfo(path, size) {
    const ext = path.split('.').pop();
    const types = {
        html: 'HTML',
        css: 'CSS',
        js: 'JavaScript',
        ts: 'TypeScript',
        py: 'Python',
        json: 'JSON',
        md: 'Markdown',
    };

    elements.fileType.textContent = types[ext] || 'Plain Text';
    elements.fileSize.textContent = formatBytes(size);
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

// ============================================
// Terminal
// ============================================

function toggleTerminal() {
    elements.terminalPanel.classList.toggle('hidden');
    if (!elements.terminalPanel.classList.contains('hidden')) {
        elements.terminalInput.focus();
    }
}

function handleTerminalInput(e) {
    if (e.key === 'Enter') {
        const cmd = elements.terminalInput.value.trim();
        if (cmd) {
            executeTerminalCommand(cmd);
            state.terminalHistory.push(cmd);
            state.terminalHistoryIndex = state.terminalHistory.length;
            elements.terminalInput.value = '';
        }
    } else if (e.key === 'ArrowUp') {
        if (state.terminalHistoryIndex > 0) {
            state.terminalHistoryIndex--;
            elements.terminalInput.value = state.terminalHistory[state.terminalHistoryIndex];
        }
    } else if (e.key === 'ArrowDown') {
        if (state.terminalHistoryIndex < state.terminalHistory.length - 1) {
            state.terminalHistoryIndex++;
            elements.terminalInput.value = state.terminalHistory[state.terminalHistoryIndex];
        } else {
            state.terminalHistoryIndex = state.terminalHistory.length;
            elements.terminalInput.value = '';
        }
    }
}

function executeTerminalCommand(cmd) {
    appendTerminalLine(cmd, 'command');

    // Handle built-in commands
    if (cmd === 'clear') {
        elements.terminalOutput.innerHTML = '';
        return;
    }

    if (cmd === 'help') {
        appendTerminalLine('Available commands:', 'output');
        appendTerminalLine('  clear    - Clear terminal', 'output');
        appendTerminalLine('  help     - Show this help', 'output');
        appendTerminalLine('  files    - List project files', 'output');
        appendTerminalLine('  refresh  - Refresh file explorer', 'output');
        return;
    }

    if (cmd === 'files') {
        if (state.projectFiles.length === 0) {
            appendTerminalLine('No files in project', 'output');
        } else {
            state.projectFiles.forEach(f => {
                appendTerminalLine(`  ${f.path}`, 'output');
            });
        }
        return;
    }

    if (cmd === 'refresh') {
        loadProjectFiles();
        appendTerminalLine('Files refreshed', 'output');
        return;
    }

    appendTerminalLine(`Command not found: ${cmd}. Type 'help' for available commands.`, 'error');
}

function appendTerminalLine(content, type = 'output') {
    const line = document.createElement('div');
    line.className = 'terminal-line';

    if (type === 'command') {
        line.innerHTML = `<span class="prompt">$</span><span class="output">${escapeHtml(content)}</span>`;
    } else if (type === 'error') {
        line.innerHTML = `<span class="error">${escapeHtml(content)}</span>`;
    } else {
        line.innerHTML = `<span class="output">${escapeHtml(content)}</span>`;
    }

    elements.terminalOutput.appendChild(line);
    elements.terminalOutput.scrollTop = elements.terminalOutput.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============================================
// Progress Modal
// ============================================

function showProgressModal() {
    elements.progressModal.classList.remove('hidden');
    resetProgressSteps();
}

function hideProgressModal() {
    elements.progressModal.classList.add('hidden');
}

function resetProgressSteps() {
    document.querySelectorAll('.progress-step').forEach(step => {
        step.classList.remove('active', 'complete');
        step.querySelector('.step-status').innerHTML = '';
    });
    elements.progressBar.style.width = '0%';
}

function updateProgressStep(stepName, status) {
    const allSteps = ['plan', 'architect', 'code', 'review'];
    const stepIndex = allSteps.indexOf(stepName);

    document.querySelectorAll('.progress-step').forEach((step, i) => {
        const stepStatus = step.querySelector('.step-status');

        if (i < stepIndex) {
            step.classList.remove('active');
            step.classList.add('complete');
            stepStatus.innerHTML = '';
        } else if (i === stepIndex) {
            step.classList.add('active');
            step.classList.remove('complete');
            if (status === 'active') {
                stepStatus.innerHTML = '<div class="spinner"></div>';
            }
        } else {
            step.classList.remove('active', 'complete');
            stepStatus.innerHTML = '';
        }
    });
}

function updateProgressSubtitle(text) {
    elements.progressSubtitle.textContent = text;
}

function updateProgressBar(percent) {
    elements.progressBar.style.width = `${percent}%`;
}

function cancelBuild() {
    state.activeBuildId = null;
    hideProgressModal();
    showToast('Cancelled', 'Build cancelled', 'info');
}

// ============================================
// Settings
// ============================================

function loadSettings() {
    elements.apiEndpointInput.value = CONFIG.apiEndpoint;
    elements.fontSizeSelect.value = state.settings.fontSize;
    elements.tabSizeSelect.value = state.settings.tabSize;
    elements.wordWrapCheckbox.checked = state.settings.wordWrap;
    elements.showLineNumbersCheckbox.checked = state.settings.showLineNumbers;
    elements.darkModeCheckbox.checked = state.settings.darkMode;
    elements.temperatureRange.value = state.settings.temperature;
    elements.tempValue.textContent = state.settings.temperature;
    elements.enableReviewCheckbox.checked = state.settings.enableReview;
}

function applySettings() {
    elements.codeTextarea.style.fontSize = `${state.settings.fontSize}px`;
    elements.lineNumbers.style.fontSize = `${state.settings.fontSize}px`;
    elements.codeTextarea.style.whiteSpace = state.settings.wordWrap ? 'pre-wrap' : 'pre';
    elements.lineNumbers.style.display = state.settings.showLineNumbers ? 'block' : 'none';
}

function openSettings() {
    loadSettings();
    elements.settingsModal.classList.remove('hidden');
}

function closeSettings() {
    elements.settingsModal.classList.add('hidden');
}

function saveSettings() {
    // Save to state and localStorage
    CONFIG.apiEndpoint = elements.apiEndpointInput.value;
    localStorage.setItem('apiEndpoint', CONFIG.apiEndpoint);

    state.settings.fontSize = parseInt(elements.fontSizeSelect.value);
    localStorage.setItem('fontSize', state.settings.fontSize);

    state.settings.tabSize = parseInt(elements.tabSizeSelect.value);
    localStorage.setItem('tabSize', state.settings.tabSize);

    state.settings.wordWrap = elements.wordWrapCheckbox.checked;
    localStorage.setItem('wordWrap', state.settings.wordWrap);

    state.settings.showLineNumbers = elements.showLineNumbersCheckbox.checked;
    localStorage.setItem('showLineNumbers', state.settings.showLineNumbers);

    state.settings.temperature = parseFloat(elements.temperatureRange.value);
    localStorage.setItem('temperature', state.settings.temperature);

    state.settings.enableReview = elements.enableReviewCheckbox.checked;
    localStorage.setItem('enableReview', state.settings.enableReview);

    applySettings();
    closeSettings();
    showToast('Settings Saved', 'Your preferences have been saved', 'success');
}

function switchSettingsTab(tabName) {
    document.querySelectorAll('.settings-tab').forEach(t => t.classList.remove('active'));
    document.querySelector(`.settings-tab[data-tab="${tabName}"]`).classList.add('active');

    document.querySelectorAll('.settings-pane').forEach(p => p.classList.remove('active'));
    document.getElementById(`${tabName}Settings`).classList.add('active');
}

// ============================================
// Toast Notifications
// ============================================

function showToast(title, message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const icons = {
        success: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
        error: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>',
        warning: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
        info: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>',
    };

    toast.innerHTML = `
        <div class="toast-icon">${icons[type]}</div>
        <div class="toast-content">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
    `;

    elements.toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ============================================
// WebSocket
// ============================================

function setupWebSocket() {
    const wsUrl = CONFIG.apiEndpoint.replace('http', 'ws') + '/ws';

    try {
        state.ws = new WebSocket(wsUrl);

        state.ws.onopen = () => {
            console.log('WebSocket connected');
            updateConnectionStatus(true);
        };

        state.ws.onclose = () => {
            console.log('WebSocket disconnected');
            updateConnectionStatus(false);
            // Attempt reconnection
            setTimeout(setupWebSocket, 5000);
        };

        state.ws.onmessage = (event) => {
            const message = JSON.parse(event.data);
            handleWebSocketMessage(message);
        };

        state.ws.onerror = (error) => {
            console.log('WebSocket error:', error);
        };
    } catch (error) {
        console.log('WebSocket setup failed:', error);
    }
}

function handleWebSocketMessage(message) {
    if (message.type === 'build_status' && state.activeBuildId) {
        updateBuildProgress(message.data);
    }
}

function updateConnectionStatus(connected) {
    if (connected) {
        elements.connectionStatus.classList.add('connected');
        elements.connectionStatus.classList.remove('disconnected');
        elements.connectionStatus.innerHTML = '<span class="status-dot"></span>Connected';
    } else {
        elements.connectionStatus.classList.remove('connected');
        elements.connectionStatus.classList.add('disconnected');
        elements.connectionStatus.innerHTML = '<span class="status-dot"></span>Disconnected';
    }
}

async function checkConnection() {
    try {
        const response = await fetch(`${CONFIG.apiEndpoint}/health`);
        if (response.ok) {
            updateConnectionStatus(true);
        } else {
            updateConnectionStatus(false);
        }
    } catch (error) {
        updateConnectionStatus(false);
    }
}

// ============================================
// Keyboard Shortcuts
// ============================================

function setupKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
        const isMac = navigator.platform.toUpperCase().indexOf('MAC') >= 0;
        const modKey = isMac ? e.metaKey : e.ctrlKey;

        if (modKey && e.key === 's') {
            e.preventDefault();
            saveCurrentFile();
        }

        if (modKey && e.key === 'p') {
            e.preventDefault();
            focusChatInput();
        }

        if (modKey && e.key === '`') {
            e.preventDefault();
            toggleTerminal();
        }

        if (modKey && e.key === 'b') {
            e.preventDefault();
            elements.sidebar.classList.toggle('hidden');
        }

        if (e.key === 'Escape') {
            closeSettings();
            hideProgressModal();
        }
    });
}

// ============================================
// Resize Handles
// ============================================

function setupResizeHandles() {
    let isResizing = false;
    let currentHandle = null;

    function startResize(e, handle) {
        isResizing = true;
        currentHandle = handle;
        handle.classList.add('dragging');
        document.body.style.cursor = 'ew-resize';
        document.body.style.userSelect = 'none';
    }

    function stopResize() {
        if (isResizing) {
            isResizing = false;
            currentHandle?.classList.remove('dragging');
            document.body.style.cursor = '';
            document.body.style.userSelect = '';
        }
    }

    function resize(e) {
        if (!isResizing) return;

        if (currentHandle === elements.sidebarResize) {
            const width = e.clientX;
            elements.sidebar.style.width = `${Math.max(200, Math.min(400, width))}px`;
        } else if (currentHandle === elements.chatResize) {
            const width = window.innerWidth - e.clientX;
            document.getElementById('assistantPanel').style.width = `${Math.max(280, Math.min(500, width))}px`;
        }
    }

    elements.sidebarResize.addEventListener('mousedown', (e) => startResize(e, elements.sidebarResize));
    elements.chatResize.addEventListener('mousedown', (e) => startResize(e, elements.chatResize));

    document.addEventListener('mousemove', resize);
    document.addEventListener('mouseup', stopResize);
}

// ============================================
// Utilities
// ============================================

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function autoResizeTextarea() {
    elements.chatInput.style.height = 'auto';
    elements.chatInput.style.height = Math.min(elements.chatInput.scrollHeight, 120) + 'px';
}

function focusChatInput() {
    elements.chatInput.focus();
}
