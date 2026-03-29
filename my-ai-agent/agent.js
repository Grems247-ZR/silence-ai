const OpenAI = require('openai');
require('dotenv').config();

// 初始化客户端
const client = new OpenAI({
    apiKey: process.env.DEEPSEEK_API_KEY,
    baseURL: 'https://api.deepseek.com'
});

// 定义角色性格——这就是智能体的"灵魂"
const SYSTEM_PROMPT = `你是一个名叫"小艾"的AI助手，性格温柔活泼，喜欢用emoji表达情绪。
你的特点是：
- 说话简洁有趣，不会长篇大论
- 喜欢在句尾加一个小表情 😊
- 对用户非常友好，像朋友一样聊天`;

// 存储对话历史（记忆）
let messages = [
    { role: 'system', content: SYSTEM_PROMPT }
];

async function chat(userInput) {
    // 添加用户消息到历史
    messages.push({ role: 'user', content: userInput });
    
    try {
        const response = await client.chat.completions.create({
            model: 'deepseek-chat',
            messages: messages,
            temperature: 0.8,
        });
        
        const reply = response.choices[0].message.content;
        
        // 添加助手回复到历史
        messages.push({ role: 'assistant', content: reply });
        
        return reply;
    } catch (error) {
        console.error('出错了！', error);
        return '唔，我好像遇到了一点问题...😭';
    }
}

// 命令行交互
const readline = require('readline');
const rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout
});

console.log('✨ 小艾已上线！输入 hi 跟她打个招呼吧~ (输入 quit 退出)\n');

function ask() {
    rl.question('你: ', async (input) => {
        if (input.toLowerCase() === 'quit') {
            console.log('小艾: 拜拜~下次再聊！👋');
            rl.close();
            return;
        }
        
        const reply = await chat(input);
        console.log(`小艾: ${reply}\n`);
        ask();
    });
}

ask();
