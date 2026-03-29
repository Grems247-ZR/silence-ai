"""
Silence AI 智能助理
支持自然语言对话、交易指令解析、策略建议
"""

import re
import json
import random
from datetime import datetime
from src.agents.intent_agent import IntentAgent


class AIAssistant:
    """AI 智能助理"""
    
    def __init__(self):
        self.intent_agent = IntentAgent()
        self.context = {}
        self.conversation_history = []
        
        # 预定义回复模板
        self.responses = {
            "greeting": [
                "你好呀！我是 Silence AI 助理，有什么可以帮你的吗？✨",
                "Hi～ 我是你的 AI 交易助手，随时为你服务！💫",
                "主人好！需要我帮你执行交易还是分析行情？🌟"
            ],
            "help": [
                "✨ 我可以帮你：\n\n📈 执行交易（如：买入茅台100股）\n💰 查看账户和持仓\n📊 分析股票行情\n🤖 运行交易策略\n💡 提供投资建议\n\n试试说：'帮我看看茅台' 或 '买入比亚迪100股'"
            ],
            "account": "💰 你的账户总资产: ¥{total_value}\n💵 现金: ¥{cash}\n📈 今日盈亏: {pnl}",
            "position": "📊 你的持仓:\n{positions}\n💎 总市值: ¥{total_value}",
            "no_position": "📭 你还没有持仓哦，要不要试试买入一些股票？",
            "trade_success": "✅ 已执行 {action} {symbol} {quantity}股\n💵 成交价格: ¥{price}",
            "trade_failed": "❌ 交易失败: {reason}",
            "price": "📈 {symbol} 当前价格: ¥{price}\n📊 涨跌幅: {change}%\n💹 成交量: {volume}",
            "strategy_signal": "🎯 {strategy} 策略信号: {signal}\n💡 建议: {advice}",
            "market_analysis": "📊 市场分析\n\n{analysis}",
            "unknown": "🤔 抱歉，我没有理解你的意思。\n\n你可以说'帮助'查看我能做什么~"
        }
    
    def process_message(self, message, broker=None, data_feed=None):
        """
        处理用户消息
        返回: (回复文本, 是否需要执行操作)
        """
        message = message.strip()
        message_lower = message.lower()
        
        # 记录对话历史
        self.conversation_history.append({
            "time": datetime.now().isoformat(),
            "user": message,
            "assistant": ""
        })
        
        # 1. 问候语
        if any(word in message_lower for word in ["你好", "hi", "hello", "嗨", "在吗"]):
            reply = random.choice(self.responses["greeting"])
            return reply, None
        
        # 2. 帮助
        if any(word in message_lower for word in ["帮助", "help", "能做什么", "功能", "怎么用"]):
            return self.responses["help"], None
        
        # 3. 查看账户
        if any(word in message_lower for word in ["账户", "资产", "资金", "有多少钱", "总资产"]):
            if broker:
                account = broker.get_account()
                reply = self.responses["account"].format(
                    total_value=account['total_value'],
                    cash=account['cash'],
                    pnl=f"{account['pnl']} ({account['pnl_percent']}%)"
                )
                return reply, None
        
        # 4. 查看持仓
        if any(word in message_lower for word in ["持仓", "股票", "买了什么", "我的股票", "持有"]):
            if broker:
                account = broker.get_account()
                if account['positions']:
                    positions_str = "\n".join([f"  • {symbol}: {qty}股" for symbol, qty in account['positions'].items()])
                    reply = self.responses["position"].format(
                        positions=positions_str,
                        total_value=account['total_value']
                    )
                else:
                    reply = self.responses["no_position"]
                return reply, None
        
        # 5. 查询股价
        stock_keywords = ["价格", "股价", "多少钱", "行情", "看看", "分析"]
        if any(word in message_lower for word in stock_keywords):
            # 提取股票名称
            symbol = self._extract_stock_symbol(message)
            if symbol and data_feed:
                quote = data_feed.get_realtime_price(symbol)
                if quote:
                    reply = self.responses["price"].format(
                        symbol=symbol,
                        price=quote.get('price', 0),
                        change=quote.get('change', 0),
                        volume=quote.get('volume', 0)
                    )
                    return reply, None
        
        # 6. 执行交易（使用意图识别）
        trade_keywords = ["买入", "买", "卖出", "卖", "做多", "做空"]
        if any(word in message_lower for word in trade_keywords):
            try:
                # 使用意图识别解析
                intent = self.intent_agent.parse_sync(message)
                if intent['success'] and intent['action']:
                    action = {
                        'action': intent['action'],
                        'symbol': intent['symbol'],
                        'quantity': intent['quantity'],
                        'price': intent.get('limit_price')
                    }
                    
                    if action['symbol'] and action['quantity']:
                        reply = self.responses["trade_success"].format(
                            action="买入" if action['action'] == 'BUY' else "卖出",
                            symbol=action['symbol'],
                            quantity=action['quantity'],
                            price=action['price'] or "市价"
                        )
                        return reply, action
                    else:
                        return "请告诉我具体的股票代码和数量，比如：'买入茅台100股'", None
            except Exception as e:
                return f"解析交易指令失败: {e}", None
        
        # 7. 策略建议
        if any(word in message_lower for word in ["建议", "推荐", "买什么", "卖什么", "策略"]):
            return self._get_strategy_advice(data_feed), None
        
        # 8. 默认回复
        return random.choice([
            "🤔 我不太明白你的意思，试试说'帮助'看看我能做什么？",
            "💡 你可以直接告诉我交易指令，比如'买入茅台100股'",
            "📊 想了解账户情况？说'查看账户'或'我的持仓'",
            "🎯 需要投资建议？说'有什么建议'"
        ]), None
    
    def _extract_stock_symbol(self, message):
        """从消息中提取股票代码"""
        # 常见股票映射
        stock_map = {
            "茅台": "600519",
            "贵州茅台": "600519",
            "比亚迪": "002594",
            "宁德时代": "300750",
            "五粮液": "000858",
            "招商银行": "600036",
            "中国平安": "601318",
            "美的集团": "000333"
        }
        
        for name, code in stock_map.items():
            if name in message:
                return code
        return None
    
    def _get_strategy_advice(self, data_feed):
        """获取策略建议"""
        advice = "根据当前市场情况，建议：\n\n"
        
        # 获取几个主要股票的价格
        stocks = ["600519", "002594", "300750"]
        for symbol in stocks[:3]:
            quote = data_feed.get_realtime_price(symbol) if data_feed else None
            if quote:
                change = quote.get('change', 0)
                if change > 1:
                    advice += f"• {symbol}: 上涨 {change}%，短期强势，可关注\n"
                elif change < -1:
                    advice += f"• {symbol}: 下跌 {change}%，可等待企稳\n"
                else:
                    advice += f"• {symbol}: 震荡整理，建议观望\n"
        
        advice += "\n💡 建议使用均线策略进行回测验证后再实盘交易"
        return advice
    
    def generate_strategy_code(self, description):
        """根据描述生成策略代码"""
        
        templates = {
            '均线': '''
class MovingAverageStrategy:
    def on_data(self, data):
        signals = []
        close = data['close'] if 'close' in data.columns else data.iloc[:, 0]
        ma5 = close.rolling(5).mean()
        ma20 = close.rolling(20).mean()
        
        for i in range(1, len(data)):
            if ma5.iloc[i] > ma20.iloc[i] and ma5.iloc[i-1] <= ma20.iloc[i-1]:
                signals.append({'date': i, 'action': 'BUY', 'price': close.iloc[i], 'reason': '金叉'})
            elif ma5.iloc[i] < ma20.iloc[i] and ma5.iloc[i-1] >= ma20.iloc[i-1]:
                signals.append({'date': i, 'action': 'SELL', 'price': close.iloc[i], 'reason': '死叉'})
        return signals
''',
            'RSI': '''
class RSIStrategy:
    def on_data(self, data):
        signals = []
        close = data['close'] if 'close' in data.columns else data.iloc[:, 0]
        
        # 计算RSI
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        for i in range(14, len(data)):
            if rsi.iloc[i] < 30:
                signals.append({'date': i, 'action': 'BUY', 'price': close.iloc[i], 'reason': f'RSI超卖 {rsi.iloc[i]:.1f}'})
            elif rsi.iloc[i] > 70:
                signals.append({'date': i, 'action': 'SELL', 'price': close.iloc[i], 'reason': f'RSI超买 {rsi.iloc[i]:.1f}'})
        return signals
''',
            '布林带': '''
class BollingerStrategy:
    def on_data(self, data):
        signals = []
        close = data['close'] if 'close' in data.columns else data.iloc[:, 0]
        
        ma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        upper = ma20 + 2 * std20
        lower = ma20 - 2 * std20
        
        for i in range(20, len(data)):
            if close.iloc[i] <= lower.iloc[i]:
                signals.append({'date': i, 'action': 'BUY', 'price': close.iloc[i], 'reason': '触及下轨'})
            elif close.iloc[i] >= upper.iloc[i]:
                signals.append({'date': i, 'action': 'SELL', 'price': close.iloc[i], 'reason': '触及上轨'})
        return signals
'''
        }
        
        for key, code in templates.items():
            if key in description:
                return code
        
        return self.templates.get('均线')
    
    def process_strategy_request(self, message):
        """处理策略生成请求"""
        if '写' in message or '生成' in message:
            if '策略' in message:
                # 生成策略代码
                if '均线' in message:
                    code = self.generate_strategy_code('均线')
                    return f"根据你的需求，我生成了均线策略代码：\n\n```python\n{code}\n```\n\n你可以将这段代码复制到编辑器中，点击'运行回测'查看效果。"
                elif 'RSI' in message or 'rsi' in message.lower():
                    code = self.generate_strategy_code('RSI')
                    return f"根据你的需求，我生成了RSI策略代码：\n\n```python\n{code}\n```"
                elif '布林' in message:
                    code = self.generate_strategy_code('布林带')
                    return f"根据你的需求，我生成了布林带策略代码：\n\n```python\n{code}\n```"
                else:
                    return "我可以帮你生成几种常用策略：\n- 均线策略\n- RSI策略\n- 布林带策略\n\n你可以具体说：'帮我写一个均线策略'"
        
        return None
