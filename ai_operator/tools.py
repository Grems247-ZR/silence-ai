"""
AI 操作工具集
"""

import os
import subprocess
import json
import pyautogui
import keyboard
import time
from pathlib import Path


class ComputerTools:
    """电脑操作工具"""
    
    def __init__(self):
        pyautogui.FAILSAFE = True
        self.screen_width, self.screen_height = pyautogui.size()
    
    def type_text(self, text):
        """输入文本"""
        pyautogui.write(text)
        return f"已输入: {text}"
    
    def press_key(self, key):
        """按键"""
        keyboard.press_and_release(key)
        return f"已按键: {key}"
    
    def click(self, x=None, y=None):
        """点击"""
        if x is None or y is None:
            x, y = pyautogui.position()
        pyautogui.click(x, y)
        return f"已点击位置: ({x}, {y})"
    
    def double_click(self, x=None, y=None):
        """双击"""
        if x is None or y is None:
            x, y = pyautogui.position()
        pyautogui.doubleClick(x, y)
        return f"已双击位置: ({x}, {y})"
    
    def move_mouse(self, x, y, duration=0.5):
        """移动鼠标"""
        pyautogui.moveTo(x, y, duration=duration)
        return f"鼠标已移动到: ({x}, {y})"
    
    def scroll(self, amount):
        """滚动"""
        pyautogui.scroll(amount)
        return f"已滚动: {amount}"
    
    def get_mouse_position(self):
        """获取鼠标位置"""
        x, y = pyautogui.position()
        return {"x": x, "y": y}
    
    def screenshot(self, filename=None):
        """截图"""
        if filename is None:
            filename = f"screenshot_{int(time.time())}.png"
        screenshot = pyautogui.screenshot()
        screenshot.save(filename)
        return f"截图已保存: {filename}"
    
    def open_app(self, app_name):
        """打开应用"""
        try:
            if os.name == 'posix':  # macOS/Linux
                subprocess.Popen(['open', '-a', app_name])
            else:  # Windows
                os.startfile(app_name)
            return f"已打开应用: {app_name}"
        except Exception as e:
            return f"打开失败: {str(e)}"
    
    def run_command(self, command):
        """运行终端命令"""
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True)
            return {
                "output": result.stdout,
                "error": result.stderr,
                "code": result.returncode
            }
        except Exception as e:
            return {"error": str(e)}
    
    def read_file(self, filepath):
        """读取文件"""
        try:
            with open(filepath, 'r') as f:
                content = f.read()
            return content[:5000]  # 限制长度
        except Exception as e:
            return f"读取失败: {str(e)}"
    
    def write_file(self, filepath, content):
        """写入文件"""
        try:
            with open(filepath, 'w') as f:
                f.write(content)
            return f"文件已保存: {filepath}"
        except Exception as e:
            return f"保存失败: {str(e)}"
    
    def list_directory(self, path="."):
        """列出目录"""
        try:
            files = os.listdir(path)
            return {"files": files[:50], "count": len(files)}
        except Exception as e:
            return {"error": str(e)}


class BrowserTools:
    """浏览器控制工具"""
    
    def __init__(self):
        self.browser = None
        self.page = None
    
    async def open_url(self, url):
        """打开网址"""
        try:
            from playwright.async_api import async_playwright
            
            if not self.browser:
                playwright = await async_playwright().start()
                self.browser = await playwright.chromium.launch(headless=False)
                self.page = await self.browser.new_page()
            
            await self.page.goto(url)
            return f"已打开: {url}"
        except Exception as e:
            return f"打开失败: {str(e)}"
    
    async def get_page_content(self):
        """获取页面内容"""
        if self.page:
            content = await self.page.content()
            return content[:10000]
        return "浏览器未打开"
    
    async def click_element(self, selector):
        """点击元素"""
        if self.page:
            await self.page.click(selector)
            return f"已点击: {selector}"
        return "浏览器未打开"
    
    async def fill_input(self, selector, text):
        """填写输入框"""
        if self.page:
            await self.page.fill(selector, text)
            return f"已填写: {selector}"
        return "浏览器未打开"
    
    async def close(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()
            self.browser = None
            self.page = None
            return "浏览器已关闭"


class TerminalTools:
    """终端操作工具"""
    
    def __init__(self):
        self.processes = {}
    
    def execute_python(self, code):
        """执行 Python 代码"""
        try:
            # 创建临时文件
            temp_file = f"/tmp/ai_code_{int(time.time())}.py"
            with open(temp_file, 'w') as f:
                f.write(code)
            
            # 执行
            result = subprocess.run(
                ['python', temp_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # 清理
            os.remove(temp_file)
            
            return {
                "output": result.stdout,
                "error": result.stderr,
                "code": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {"error": "执行超时"}
        except Exception as e:
            return {"error": str(e)}
    
    def run_strategy(self, strategy_name, symbol):
        """运行交易策略"""
        code = f"""
import sys
sys.path.append('/Users/liran/quant-ai-agent')
from strategies import {strategy_name}Strategy
from data.realtime import data_realtime

# 获取行情
quote = data_realtime.get_realtime_price('{symbol}')
if quote:
    strategy = {strategy_name}Strategy()
    signal = strategy.generate_signal([quote['price']])
    print(f"信号: {{signal}}")
else:
    print("无法获取行情")
"""
        return self.execute_python(code)
    
    def run_backtest(self, strategy_name, symbol, days=180):
        """运行回测"""
        code = f"""
import sys
sys.path.append('/Users/liran/quant-ai-agent')
from datetime import datetime, timedelta
from strategies import {strategy_name}Strategy
from data.realtime import data_historical
from backtest.engine import BacktestEngine

end = datetime.now().strftime('%Y%m%d')
start = (datetime.now() - timedelta(days={days})).strftime('%Y%m%d')

df = data_historical.get_daily_data('{symbol}', start, end)
if df is not None and len(df) > 0:
    strategy = {strategy_name}Strategy()
    engine = BacktestEngine()
    result = engine.run(df, strategy)
    print(f"收益率: {{result['total_return']}}%")
    print(f"回撤: {{result['max_drawdown']}}%")
else:
    print("数据不足")
"""
        return self.execute_python(code)
