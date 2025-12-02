class BookstoreChatbot {
    constructor() {
        this.isOpen = false;
        this.messages = [];
        this.init();
    }

    init() {
        this.createChatbotElements();
        this.bindEvents();
        this.addWelcomeMessage();
    }

    createChatbotElements() {
        // Create chatbot button
        const button = document.createElement('button');
        button.className = 'chatbot-button';
        button.innerHTML = '<span class="robot-icon">🤖</span>';
        button.setAttribute('aria-label', 'Open Chatbot');
        button.id = 'chatbot-button';

        // Create chat window
        const chatWindow = document.createElement('div');
        chatWindow.className = 'chatbot-window';
        chatWindow.id = 'chatbot-window';

        chatWindow.innerHTML = `
            <div class="chatbot-header">
                <h3>🤖 Bookstore Assistant</h3>
                <button class="chatbot-close" aria-label="Close Chatbot">×</button>
            </div>
            <div class="chatbot-messages" id="chatbot-messages">
                <!-- Messages will be added here -->
            </div>
            <div class="chatbot-input-container">
                <form class="chatbot-input-form" id="chatbot-form">
                    <input type="text" class="chatbot-input" id="chatbot-input" 
                           placeholder="Ask me about books, delivery, or anything else..." 
                           autocomplete="off">
                    <button type="submit" class="chatbot-send" id="chatbot-send">
                        ➤
                    </button>
                </form>
            </div>
        `;

        // Add elements to page
        document.body.appendChild(button);
        document.body.appendChild(chatWindow);

        // Store references
        this.button = button;
        this.chatWindow = chatWindow;
        this.messagesContainer = document.getElementById('chatbot-messages');
        this.input = document.getElementById('chatbot-input');
        this.form = document.getElementById('chatbot-form');
        this.sendButton = document.getElementById('chatbot-send');
    }

    bindEvents() {
        // Button click to open/close chat
        this.button.addEventListener('click', () => this.toggleChat());

        // Close button click
        const closeButton = this.chatWindow.querySelector('.chatbot-close');
        closeButton.addEventListener('click', () => this.closeChat());

        // Form submission
        this.form.addEventListener('submit', (e) => this.handleSubmit(e));

        // Input keypress for Enter key
        this.input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.handleSubmit(e);
            }
        });

        // Click outside to close
        document.addEventListener('click', (e) => {
            if (!this.chatWindow.contains(e.target) && 
                !this.button.contains(e.target) && 
                this.isOpen) {
                this.closeChat();
            }
        });

        // Escape key to close
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.isOpen) {
                this.closeChat();
            }
        });
    }

    toggleChat() {
        if (this.isOpen) {
            this.closeChat();
        } else {
            this.openChat();
        }
    }

    openChat() {
        this.isOpen = true;
        this.chatWindow.classList.add('open');
        this.button.style.display = 'none';
        this.input.focus();
        
        // Add entrance animation
        this.chatWindow.style.transform = 'scale(0.8)';
        this.chatWindow.style.opacity = '0';
        
        setTimeout(() => {
            this.chatWindow.style.transition = 'all 0.3s ease';
            this.chatWindow.style.transform = 'scale(1)';
            this.chatWindow.style.opacity = '1';
        }, 10);
    }

    closeChat() {
        this.isOpen = false;
        this.chatWindow.style.transform = 'scale(0.8)';
        this.chatWindow.style.opacity = '0';
        
        setTimeout(() => {
            this.chatWindow.classList.remove('open');
            this.button.style.display = 'flex';
            this.chatWindow.style.transition = 'none';
        }, 300);
    }

    addWelcomeMessage() {
        const welcomeMessage = `
            <div class="welcome-message">
                <h4>👋 Welcome to our Bookstore!</h4>
                <p>I'm here to help you with:</p>
                <p>• Book availability & categories<br>
                • Delivery tracking & shipping<br>
                • Account & payment help<br>
                • Returns & customer support</p>
                <p>How can I assist you today?</p>
            </div>
        `;
        
        this.messagesContainer.innerHTML = welcomeMessage;
    }

    async handleSubmit(e) {
        e.preventDefault();
        
        const message = this.input.value.trim();
        if (!message) return;

        // Add user message
        this.addMessage(message, 'user');
        this.input.value = '';

        // Show typing indicator
        this.showTypingIndicator();

        try {
            // Send message to backend
            const response = await this.sendMessage(message);
            
            // Hide typing indicator
            this.hideTypingIndicator();
            
            // Add bot response
            if (response.success) {
                this.addMessage(response.response, 'bot');
            } else {
                this.addMessage('Sorry, I encountered an error. Please try again.', 'bot');
            }
        } catch (error) {
            console.error('Chatbot error:', error);
            this.hideTypingIndicator();
            this.addMessage('Sorry, I\'m having trouble connecting right now. Please try again later.', 'bot');
        }
    }

    async sendMessage(message) {
        const response = await fetch('/chatbot/response/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.getCSRFToken()
            },
            body: JSON.stringify({ message: message })
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        return await response.json();
    }

    getCSRFToken() {
        // Try to get CSRF token from cookie
        const name = 'csrftoken';
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        
        // If no cookie, try to get from meta tag
        if (!cookieValue) {
            const metaTag = document.querySelector('meta[name=csrf-token]');
            if (metaTag) {
                cookieValue = metaTag.getAttribute('content');
            }
        }
        
        return cookieValue;
    }

    addMessage(text, sender) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `chatbot-message ${sender}`;
        
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        
        // Handle multi-line text with proper formatting
        const formattedText = this.formatMessage(text);
        
        messageDiv.innerHTML = `
            <div class="message-bubble ${sender}">${formattedText}</div>
            <div class="message-time">${time}</div>
        `;
        
        this.messagesContainer.appendChild(messageDiv);
        this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
        
        // Store message
        this.messages.push({
            text: text,
            sender: sender,
            timestamp: new Date()
        });
    }

    showTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'typing-indicator show';
        typingDiv.id = 'typing-indicator';
        typingDiv.innerHTML = `
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        `;
        
        this.messagesContainer.appendChild(typingDiv);
        this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }

    hideTypingIndicator() {
        const typingIndicator = document.getElementById('typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    formatMessage(text) {
        // Handle multi-line text and special formatting
        if (text.includes('\n')) {
            // Split by newlines and wrap each line
            const lines = text.split('\n');
            const formattedLines = lines.map(line => {
                if (line.trim() === '') return '<br>';
                if (line.match(/^\d+\./)) {
                    // Numbered list items
                    return `<div class="list-item">${this.escapeHtml(line)}</div>`;
                }
                if (line.startsWith('✅')) {
                    // Success messages
                    return `<div class="success-message">${this.escapeHtml(line)}</div>`;
                }
                return `<div class="message-line">${this.escapeHtml(line)}</div>`;
            });
            return formattedLines.join('');
        }
        
        // Single line - just escape HTML
        return this.escapeHtml(text);
    }

    // Public method to programmatically add a message
    sendBotMessage(text) {
        this.addMessage(text, 'bot');
    }

    // Public method to check if chat is open
    isChatOpen() {
        return this.isOpen;
    }
}

// Initialize chatbot when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.bookstoreChatbot = new BookstoreChatbot();
});

// Export for potential external use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = BookstoreChatbot;
}
