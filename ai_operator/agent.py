"""
AI 自主操作 Agent
"""

import json
import re
import asyncio
from typing import Dict, Any
from .tools import ComputerTools, BrowserTools, TerminalTools
from .planner import TaskPlanner


class AIOperator:
    """AI 操作员 - 可以自主操作电脑"""
    
    def __init__(self):
        self.computer = ComputerTools()
        self.browser = BrowserTools()
        self.terminal = TerminalTools()
        self.planner = TaskPlanner()
        self.context = {}
        self.actions_log = []
    
    async def execute_task(self, user_input: str) -> Dict[str, Any]:
        """执行用户任务"""
        
        # 1. 解析任务意图
        intent = self._parse_intent(user_input)
        
        # 2. 规划执行步骤
        steps = self.planner.plan(intent, user_input)
        
        # 3. 执行每一步
        results = []
        for step in steps:
            result = await self._execute_step(step)
            results.append(result)
            
            # 实时反馈
            yield {
                "status": "progress",
                "step": step,
                "result": result
            }
        
        # 4. 汇总结果
        final_result = self._summarize_results(results)
        
        yield {
            "status": "complete",
            "result": final_result,
            "actions": self.actions_log
        }
    
    def _parse_intent(self, user_input: str) -> str:
        """解析意图"""
        intents = {
            'trade': ['买入', '卖出', '交易', '买', '卖'],
            'analyze': ['分析', '查看', '查询', '价格', '行情'],
            'strategy': ['策略', '运行', '回测'],
            'automate': ['自动', '定时', '监控'],
            'file': ['文件', '保存', '读取'],
            'browser': ['浏览器', '打开网页', '搜索'],
            'terminal': ['终端', '命令', '执行']
        }
        
        for intent, keywords in intents.items():
            for keyword in keywords:
                if keyword in user_input:
                    return intent
        return 'chat'
    
    async def _execute_step(self, step: Dict) -> Dict:
        """执行单个步骤"""
        action = step.get('action')
        params = step.get('params', {})
        
        self.actions_log.append({
            'action': action,
            'params': params,
            'timestamp': __import__('time').time()
        })
        
        # 执行具体操作
        if action == 'type':
            return self.computer.type_text(params.get('text', ''))
        
        elif action == 'click':
            return self.computer.click(params.get('x'), params.get('y'))
        
        elif action == 'open_app':
            return self.computer.open_app(params.get('app', ''))
        
        elif action == 'run_command':
            return self.computer.run_command(params.get('command', ''))
        
        elif action == 'execute_python':
            return self.terminal.execute_python(params.get('code', ''))
        
        elif action == 'open_url':
            return await self.browser.open_url(params.get('url', ''))
        
        elif action == 'run_strategy':
            return self.terminal.run_strategy(
                params.get('strategy', 'MA'),
                params.get('symbol', '600519')
            )
        
        elif action == 'run_backtest':
            return self.terminal.run_backtest(
                params.get('strategy', 'MA'),
                params.get('symbol', '600519'),
                params.get('days', 180)
            )
        
        elif action == 'read_file':
            return self.computer.read_file(params.get('path', ''))
        
        elif action == 'write_file':
            return self.computer.write_file(
                params.get('path', ''),
                params.get('content', '')
            )
        
        elif action == 'screenshot':
            return self.computer.screenshot()
        
        else:
            return {"error": f"未知操作: {action}"}
    
    def _summarize_results(self, results: list) -> str:
        """汇总结果"""
        success_count = sum(1 for r in results if 'error' not in r)
        
        if success_count == len(results):
            return f"✅ 任务完成！共执行 {len(results)} 个操作，全部成功。"
        else:
            errors = [r for r in results if 'error' in r]
            return f"⚠️ 部分操作失败：{len(errors)}/{len(results)} 失败。{errors[0].get('error', '') if errors else ''}"
    
    async def start_monitoring(self, symbol, strategy, interval=60):
        """开始监控市场"""
        import asyncio
        
        while True:
            # 运行策略
            result = self.terminal.run_strategy(strategy, symbol)
            
            # 如果有信号，执行交易
            if 'BUY' in str(result) or 'SELL' in str(result):
                # 自动交易
                action = 'BUY' if 'BUY' in str(result) else 'SELL'
                # 这里可以自动执行交易
                pass
            
            await asyncio.sleep(interval)
    
    def get_status(self) -> Dict:
        """获取状态"""
        return {
            'actions_count': len(self.actions_log),
            'last_action': self.actions_log[-1] if self.actions_log else None,
            'context': self.context
        }


class TaskPlanner:
    """任务规划器"""
    
    def plan(self, intent: str, user_input: str) -> list:
        """规划执行步骤"""
        steps = []
        
        if intent == 'trade':
            # 解析交易参数
            symbol = self._extract_symbol(user_input)
            action = 'BUY' if '买' in user_input else 'SELL'
            quantity = self._extract_quantity(user_input)
            
            steps.append({
                'action': 'execute_python',
                'params': {
                    'code': f"""
import sys
sys.path.append('/Users/liran/quant-ai-agent')
from trading.broker import MockBroker
broker = MockBroker()
order = {{
    'action': '{action}',
    'symbol': '{symbol}',
    'quantity': {quantity}
}}
result = broker.place_order(order)
print(f"交易结果: {{result}}")
"""
                }
            })
        
        elif intent == 'analyze':
            symbol = self._extract_symbol(user_input)
            steps.append({
                'action': 'execute_python',
                'params': {
                    'code': f"""
import sys
sys.path.append('/Users/liran/quant-ai-agent')
from data.realtime import data_realtime
quote = data_realtime.get_realtime_price('{symbol}')
if quote:
    print(f"{symbol} 当前价格: {{quote['price']}}元")
    print(f"涨跌幅: {{quote.get('change', 0)}}%")
else:
    print("无法获取行情")
"""
                }
            })
        
        elif intent == 'strategy':
            strategy = self._extract_strategy(user_input)
            symbol = self._extract_symbol(user_input)
            
            if '回测' in user_input:
                steps.append({
                    'action': 'run_backtest',
                    'params': {'strategy': strategy, 'symbol': symbol}
                })
            else:
                steps.append({
                    'action': 'run_strategy',
                    'params': {'strategy': strategy, 'symbol': symbol}
                })
        
        elif intent == 'automate':
            symbol = self._extract_symbol(user_input)
            strategy = self._extract_strategy(user_input)
            steps.append({
                'action': 'execute_python',
                'params': {
                    'code': f"""
import asyncio
async def monitor():
    print("开始监控 {symbol}...")
    # 监控逻辑
asyncio.run(monitor())
"""
                }
            })
        
        elif intent == 'file':
            if '保存' in user_input:
                steps.append({
                    'action': 'write_file',
                    'params': {'path': 'data/output.txt', 'content': user_input}
                })
            else:
                steps.append({
                    'action': 'read_file',
                    'params': {'path': 'data/trades.json'}
                })
        
        elif intent == 'browser':
            steps.append({
                'action': 'open_url',
                'params': {'url': 'https://www.eastmoney.com'}
            })
        
        else:
            # 默认回复
            steps.append({
                'action': 'execute_python',
                'params': {
                    'code': f"print('收到: {user_input}')"
                }
            })
        
        return steps
    
    def _extract_symbol(self, text):
        """提取股票代码"""
        symbols = {
            '茅台': '600519', '五粮液': '000858',
            '比亚迪': '002594', '宁德': '300750'
        }
        for name, code in symbols.items():
            if name in text:
                return code
        return '600519'
    
    def _extract_quantity(self, text):
        """提取数量"""
        import re
        numbers = re.findall(r'\d+', text)
        return int(numbers[0]) if numbers else 100
    
    def _extract_strategy(self, text):
        """提取策略名"""
        if '均线' in text or 'MA' in text:
            return 'MA'
        if 'RSI' in text:
            return 'RSI'
        if 'MACD' in text:
            return 'MACD'
        return 'MA'
