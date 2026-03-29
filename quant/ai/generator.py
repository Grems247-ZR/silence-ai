"""
AI策略生成器 - DeepSeek版
最便宜的代码模型，注册即送500万tokens
"""

import re
import requests
import os
from typing import Tuple


class AIStrategyGenerator:
    """AI策略生成器 - 使用DeepSeek API"""
    
    def __init__(self):
        self.api_key = os.environ.get("DEEPSEEK_API_KEY", "")
        self.api_url = "https://api.deepseek.com/chat/completions"
        
        # 精简的系统提示词（减少tokens消耗）
        self.system_prompt = """你是量化交易专家。根据用户需求生成Python策略代码。

【规范】
- 策略类名以Strategy结尾
- 必须包含 __init__(self, **params) 和 on_bar(self, bar_data)
- bar_data包含: symbol, date, open, high, low, close, volume
- 可用方法: self.buy(price, qty), self.sell(price, qty), self.get_position()

【输出】只输出代码，不要解释。代码格式：
```python
class MyStrategy:
    def __init__(self, **params):
        pass
    def on_bar(self, bar_data):
        pass
```"""
    
    def generate(self, user_prompt: str) -> Tuple[str, str]:
        """生成策略代码"""
        if not user_prompt:
            return "", "请输入策略需求"
        
        if not self.api_key:
            return "", "请先配置DeepSeek API Key\n获取方法: https://platform.deepseek.com 注册即送500万tokens"
        
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "deepseek-chat",
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 2048
        }
        
        try:
            response = requests.post(self.api_url, json=payload, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                content = data['choices'][0]['message']['content']
                code = self._extract_code(content)
                return code, ""
            elif response.status_code == 401:
                return "", "API Key无效，请检查配置"
            else:
                return "", f"API错误: {response.status_code}"
                
        except requests.exceptions.Timeout:
            return "", "请求超时，请重试"
        except Exception as e:
            return "", f"请求失败: {str(e)}"
    
    def _extract_code(self, content: str) -> str:
        """提取代码块"""
        pattern = r"```python\n(.*?)```"
        match = re.search(pattern, content, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        pattern = r"```\n(.*?)```"
        match = re.search(pattern, content, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        return content.strip()
    
    def repair(self, code: str, error: str) -> Tuple[str, str]:
        """修复错误代码"""
        prompt = f"""代码运行出错，请修复：

错误：{error}

代码：
{code}

输出修复后的完整代码："""
        
        return self.generate(prompt)


# 全局实例
ai_generator = AIStrategyGenerator()
