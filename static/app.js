/**
 * Gemini Chatbot - Frontend JavaScript
 * Handles chat interactions, persona selection, and settings
 */

// State
const state = {
    sessionId: 'default',
    currentPersona: 'default',
    personas: [],
    isLoading: false,
    config: {
        temperature: 0.7,
        maxTokens: 2048,
        topP: 0.95,
        topK: 40
    }
};

// DOM Elements
const messagesContainer = document.getElementById('messages');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const personaGrid = document.getElementById('persona-grid');
const currentPersonaBadge = document.getElementById('current-persona');
const welcomeMessage = document.getElementById('welcome');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadPersonas();
    setupEventListeners();
    setupSettingsListeners();
    autoResizeTextarea();
});

// Event Listeners
function setupEventListeners() {
    // Send on Enter (but not Shift+Enter)
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // Auto-resize textarea
    messageInput.addEventListener('input', autoResizeTextarea);
}

function setupSettingsListeners() {
    // Temperature
    const tempSlider = document.getElementById('temperature');
    const tempValue = document.getElementById('temp-value');
    tempSlider.addEventListener('input', () => {
        tempValue.textContent = tempSlider.value;
        state.config.temperature = parseFloat(tempSlider.value);
        updateConfig();
    });

    // Max Tokens
    const tokensSlider = document.getElementById('max-tokens');
    const tokensValue = document.getElementById('tokens-value');
    tokensSlider.addEventListener('input', () => {
        tokensValue.textContent = tokensSlider.value;
        state.config.maxTokens = parseInt(tokensSlider.value);
        updateConfig();
    });

    // Top-P
    const topPSlider = document.getElementById('top-p');
    const topPValue = document.getElementById('topp-value');
    topPSlider.addEventListener('input', () => {
        topPValue.textContent = topPSlider.value;
        state.config.topP = parseFloat(topPSlider.value);
        updateConfig();
    });

    // Top-K
    const topKSlider = document.getElementById('top-k');
    const topKValue = document.getElementById('topk-value');
    topKSlider.addEventListener('input', () => {
        topKValue.textContent = topKSlider.value;
        state.config.topK = parseInt(topKSlider.value);
        updateConfig();
    });
}

function autoResizeTextarea() {
    messageInput.style.height = 'auto';
    messageInput.style.height = Math.min(messageInput.scrollHeight, 200) + 'px';
}

// API Functions
async function loadPersonas() {
    try {
        const response = await fetch('/api/personas');
        const data = await response.json();
        state.personas = data.personas;
        renderPersonas();
    } catch (error) {
        console.error('Failed to load personas:', error);
        showToast('Failed to load personas', 'error');
    }
}

async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message || state.isLoading) return;

    // Hide welcome message
    if (welcomeMessage) {
        welcomeMessage.style.display = 'none';
    }

    // Add user message
    addMessage(message, 'user');
    messageInput.value = '';
    autoResizeTextarea();

    // Show loading
    state.isLoading = true;
    sendBtn.disabled = true;
    const loadingId = showTypingIndicator();

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: message,
                session_id: state.sessionId
            })
        });

        const data = await response.json();
        removeTypingIndicator(loadingId);

        if (data.success) {
            addMessage(data.response, 'bot', data.is_command);

            if (data.should_clear) {
                // Clear UI after a moment
                setTimeout(() => {
                    clearMessagesUI();
                }, 100);
            }
        } else {
            addMessage(data.response || 'An error occurred', 'bot', false, true);
        }
    } catch (error) {
        console.error('Failed to send message:', error);
        removeTypingIndicator(loadingId);
        addMessage('Failed to connect to the server. Please try again.', 'bot', false, true);
    } finally {
        state.isLoading = false;
        sendBtn.disabled = false;
        messageInput.focus();
    }
}

async function setPersona(personaId) {
    try {
        await fetch('/api/persona', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: state.sessionId,
                persona_id: personaId
            })
        });

        state.currentPersona = personaId;
        updatePersonaBadge();
        renderPersonas();
        showToast('Persona updated!', 'success');
    } catch (error) {
        console.error('Failed to set persona:', error);
        showToast('Failed to update persona', 'error');
    }
}

async function updateConfig() {
    // Debounce config updates
    clearTimeout(state.configTimeout);
    state.configTimeout = setTimeout(async () => {
        try {
            await fetch('/api/config', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    session_id: state.sessionId,
                    temperature: state.config.temperature,
                    max_tokens: state.config.maxTokens,
                    top_p: state.config.topP,
                    top_k: state.config.topK
                })
            });
        } catch (error) {
            console.error('Failed to update config:', error);
        }
    }, 500);
}

async function clearChat() {
    try {
        await fetch('/api/clear', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: state.sessionId
            })
        });

        clearMessagesUI();
        showToast('Conversation cleared!', 'success');
    } catch (error) {
        console.error('Failed to clear chat:', error);
        showToast('Failed to clear chat', 'error');
    }
}

// UI Functions
function renderPersonas() {
    personaGrid.innerHTML = state.personas.map(persona => `
        <div class="persona-card ${persona.id === state.currentPersona ? 'active' : ''}" 
             onclick="setPersona('${persona.id}')">
            <span class="icon">${persona.icon}</span>
            <div class="info">
                <div class="name">${persona.name}</div>
                <div class="description">${persona.description}</div>
            </div>
        </div>
    `).join('');
}

function updatePersonaBadge() {
    const persona = state.personas.find(p => p.id === state.currentPersona);
    if (persona) {
        currentPersonaBadge.innerHTML = `
            <span class="icon">${persona.icon}</span>
            <span class="name">${persona.name}</span>
        `;
    }
}

function addMessage(content, type, isCommand = false, isError = false) {
    const avatar = type === 'user' ? '👤' : (state.personas.find(p => p.id === state.currentPersona)?.icon || '🤖');

    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;

    // Parse markdown-like content for bot messages
    let formattedContent = content;
    if (type === 'bot') {
        formattedContent = formatMessage(content);
    }

    messageDiv.innerHTML = `
        <div class="avatar">${avatar}</div>
        <div class="content ${isCommand ? 'command-response' : ''} ${isError ? 'error-response' : ''}">
            ${formattedContent}
        </div>
    `;

    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
}

function formatMessage(content) {
    // Basic markdown formatting
    let formatted = content
        // Code blocks
        .replace(/```(\w+)?\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>')
        // Inline code
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        // Bold
        .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
        // Italic
        .replace(/\*([^*]+)\*/g, '<em>$1</em>')
        // Headers
        .replace(/^### (.+)$/gm, '<h3>$1</h3>')
        .replace(/^## (.+)$/gm, '<h2>$1</h2>')
        .replace(/^# (.+)$/gm, '<h1>$1</h1>')
        // Line breaks
        .replace(/\n/g, '<br>');

    return formatted;
}

function showTypingIndicator() {
    const id = 'typing-' + Date.now();
    const typingDiv = document.createElement('div');
    typingDiv.id = id;
    typingDiv.className = 'message bot';
    typingDiv.innerHTML = `
        <div class="avatar">🤖</div>
        <div class="content">
            <div class="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;
    messagesContainer.appendChild(typingDiv);
    scrollToBottom();
    return id;
}

function removeTypingIndicator(id) {
    const element = document.getElementById(id);
    if (element) {
        element.remove();
    }
}

function clearMessagesUI() {
    // Keep only welcome message
    messagesContainer.innerHTML = `
        <div class="welcome-message" id="welcome">
            <div class="icon">🤖</div>
            <h2>Conversation Cleared!</h2>
            <p>Start fresh! I'm ready to help with anything you need.</p>
            <div class="suggestions">
                <span class="suggestion" onclick="askSuggestion('What can you help me with?')">What can you help me with?</span>
                <span class="suggestion" onclick="askSuggestion('Tell me a story')">Tell me a story</span>
                <span class="suggestion" onclick="askSuggestion('Explain quantum computing')">Explain quantum computing</span>
            </div>
        </div>
    `;
}

function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function showToast(message, type = 'success') {
    const toastContainer = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span>${type === 'success' ? '✅' : '❌'}</span>
        <span>${message}</span>
    `;
    toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, 3000);
}

// Helper Functions
function askSuggestion(suggestion) {
    messageInput.value = suggestion;
    sendMessage();
}

function sendCommand(command) {
    messageInput.value = command;
    sendMessage();
}
