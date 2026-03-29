"""
本地AI策略生成器 - 针对低配置电脑优化
使用 Qwen2.5-Coder:1.5b 模型
"""

import re
import requests
from typing import Tuple


class LocalAIGenerator:
    """本地AI策略生成器 - 轻量优化版"""
    
    def __init__(self, model="qwen-coder-lite"):
        self.model = model
        self.ollama_url = "http://localhost:11434/api/generate"
        self.available = False
        self._check_ollama()
    
    def _check_ollama(self):
        """检查Ollama服务"""
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=2)
            if response.status_code == 200:
                models = response.json().get('models', [])
                model_names = [m.get('name', '') for m in models]
                
                # 检查可用模型
                if any('qwen' in name for name in model_names):
                    self.available = True
                    print("✅ 本地AI模型已就绪")
                else:
                    print("⚠️ 请先下载模型: ollama pull qwen2.5-coder:1.5b")
        except:
            print("⚠️ Ollama服务未运行，请执行: ollama serve")
    
    def generate(self, user_prompt: str) -> Tuple[str, str]:
        """生成策略代码"""
        if not self.available:
            return "", "本地AI服务不可用，请先运行: ollama serve"
        
        if not user_prompt:
            return "", "请输入策略需求"
        
        # 精简提示词（减少tokens，加快速度）
        prompt = f"""生成量化策略Python代码。需求：{user_prompt}

要求：
- 类名以Strategy结尾
- 包含 __init__ 和 on_bar 方法
- on_bar接收bar_data字典(close,open,high,low,volume)
- 可用 self.buy(price,qty) 和 self.sell(price,qty)

只输出代码，不要解释。"""
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,
                "num_predict": 1024,
                "num_ctx": 1024
            }
        }
        
        try:
            response = requests.post(self.ollama_url, json=payload, timeout=45)
            
            if response.status_code == 200:
                data = response.json()
                content = data.get('response', '')
                code = self._extract_code(content)
                return code, ""
            else:
                return "", f"错误: {response.status_code}"
                
        except requests.exceptions.Timeout:
            return "", "请求超时"
        except Exception as e:
            return "", f"失败: {str(e)}"
    
    def _extract_code(self, content: str) -> str:
        """提取代码"""
        pattern = r"```python\n(.*?)```"
        match = re.search(pattern, content, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # 尝试直接返回
        if 'class' in content and 'def' in content:
            return content.strip()
        
        return content.strip()


# 全局实例
local_generator = LocalAIGenerator()
