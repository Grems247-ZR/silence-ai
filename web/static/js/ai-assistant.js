// 简单的 AI 助理 JS
document.addEventListener('DOMContentLoaded', function() {
    // 创建 AI 助理容器
    const container = document.createElement('div');
    container.className = 'ai-assistant-container';
    container.innerHTML = `
        <div class="ai-assistant-toggle" id="aiToggle">
            🤖
        </div>
        <div class="ai-assistant-panel" id="aiPanel">
            <div class="ai-header">
                <span>🤖 Silence AI 助理</span>
                <button id="closePanel" style="background:none;border:none;color:white;font-size:20px;cursor:pointer;">×</button>
            </div>
            <div class="ai-chat-area" id="chatArea">
                <div class="message ai">
                    <div class="message-content">你好！我是 Silence AI 助理，有什么可以帮你的？</div>
                </div>
            </div>
            <div class="ai-input-area">
                <input type="text" id="aiInput" placeholder="说点什么吧..." autocomplete="off">
                <button id="sendBtn">📤</button>
            </div>
        </div>
    `;
    document.body.appendChild(container);
    
    // 绑定事件
    document.getElementById('aiToggle').onclick = () => {
        const panel = document.getElementById('aiPanel');
        panel.classList.toggle('open');
    };
    
    document.getElementById('closePanel').onclick = () => {
        document.getElementById('aiPanel').classList.remove('open');
    };
    
    document.getElementById('sendBtn').onclick = sendMessage;
    document.getElementById('aiInput').onkeypress = (e) => {
        if (e.key === 'Enter') sendMessage();
    };
    
    async function sendMessage() {
        const input = document.getElementById('aiInput');
        const message = input.value.trim();
        if (!message) return;
        
        // 添加用户消息
        addMessage(message, 'user');
        input.value = '';
        
        // 显示思考中
        const thinkingMsg = addThinkingMessage();
        
        try {
            const response = await fetch('/api/ai/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message })
            });
            const data = await response.json();
            
            // 移除思考消息
            if (thinkingMsg) thinkingMsg.remove();
            
            // 添加 AI 回复
            addMessage(data.reply, 'ai');
            
            // 如果有交易指令，刷新页面数据
            if (data.action && window.loadAccount) {
                window.loadAccount();
                window.loadQuotes();
            }
        } catch (error) {
            if (thinkingMsg) thinkingMsg.remove();
            addMessage('抱歉，我遇到了一点问题~', 'ai');
        }
    }
    
    function addMessage(text, sender) {
        const chatArea = document.getElementById('chatArea');
        const div = document.createElement('div');
        div.className = `message ${sender}`;
        div.innerHTML = `<div class="message-content">${escapeHtml(text)}</div>`;
        chatArea.appendChild(div);
        chatArea.scrollTop = chatArea.scrollHeight;
        return div;
    }
    
    function addThinkingMessage() {
        const chatArea = document.getElementById('chatArea');
        const div = document.createElement('div');
        div.className = 'message ai';
        div.id = 'thinkingMsg';
        div.innerHTML = `<div class="message-content"><span class="thinking">●●●</span></div>`;
        chatArea.appendChild(div);
        chatArea.scrollTop = chatArea.scrollHeight;
        return div;
    }
    
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
});
