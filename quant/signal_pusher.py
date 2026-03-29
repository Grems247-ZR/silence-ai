"""
交易信号推送模块
支持 WebSocket、邮件、Webhook 推送
"""

import threading
import time
import smtplib
import requests
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum


class PushMethod(Enum):
    WEBSOCKET = "websocket"
    EMAIL = "email"
    WEBHOOK = "webhook"


@dataclass
class Signal:
    """交易信号"""
    symbol: str
    name: str
    action: str  # BUY / SELL
    price: float
    reason: str
    timestamp: str
    strategy: str = ""


class SignalPusher:
    """信号推送管理器"""
    
    def __init__(self):
        self.subscribers = []
        self.signal_history = []
        self.email_config = {
            'enabled': False,
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'username': '',
            'password': '',
            'receivers': []
        }
        self.webhook_config = {
            'enabled': False,
            'url': '',
            'headers': {}
        }
        self.websocket_clients = []
    
    def add_subscriber(self, client_id: str, methods: List[str]):
        """添加订阅者"""
        self.subscribers.append({
            'id': client_id,
            'methods': methods,
            'created_at': datetime.now().isoformat()
        })
    
    def remove_subscriber(self, client_id: str):
        """移除订阅者"""
        self.subscribers = [s for s in self.subscribers if s['id'] != client_id]
    
    def push_signal(self, signal: Signal) -> Dict:
        """推送信号到所有订阅者"""
        signal_dict = {
            'symbol': signal.symbol,
            'name': signal.name,
            'action': signal.action,
            'price': signal.price,
            'reason': signal.reason,
            'timestamp': signal.timestamp,
            'strategy': signal.strategy
        }
        
        # 保存历史
        self.signal_history.append(signal_dict)
        if len(self.signal_history) > 100:
            self.signal_history = self.signal_history[-100:]
        
        results = {'websocket': 0, 'email': 0, 'webhook': 0}
        
        # 推送到 WebSocket
        results['websocket'] = self._push_websocket(signal_dict)
        
        # 发送邮件
        results['email'] = self._send_email(signal_dict)
        
        # 发送 Webhook
        results['webhook'] = self._send_webhook(signal_dict)
        
        return results
    
    def _push_websocket(self, signal: Dict) -> int:
        """WebSocket 推送"""
        # 实际实现需要与 Flask-SocketIO 集成
        # 这里返回模拟结果
        return len(self.websocket_clients)
    
    def _send_email(self, signal: Dict) -> bool:
        """发送邮件"""
        if not self.email_config['enabled']:
            return False
        
        try:
            msg = MIMEMultipart()
            msg['Subject'] = f"[交易信号] {signal['symbol']} {signal['action']}"
            msg['From'] = self.email_config['username']
            msg['To'] = ', '.join(self.email_config['receivers'])
            
            body = f"""
            <h2>交易信号</h2>
            <table border="1" cellpadding="5" style="border-collapse: collapse;">
                <tr><td>股票代码</td><td>{signal['symbol']}</td></tr>
                <tr><td>股票名称</td><td>{signal.get('name', signal['symbol'])}</td></tr>
                <tr><td>操作</td><td><b style="color: {'green' if signal['action'] == 'BUY' else 'red'}">{signal['action']}</b></td></tr>
                <tr><td>价格</td><td>¥{signal['price']}</td></tr>
                <tr><td>原因</td><td>{signal['reason']}</td></tr>
                <tr><td>策略</td><td>{signal.get('strategy', '自定义策略')}</td></tr>
                <tr><td>时间</td><td>{signal['timestamp']}</td></tr>
            </table>
            <p>此邮件由 Silence AI 自动发送</p>
            """
            
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port'])
            server.starttls()
            server.login(self.email_config['username'], self.email_config['password'])
            server.send_message(msg)
            server.quit()
            
            return True
        except Exception as e:
            print(f"邮件发送失败: {e}")
            return False
    
    def _send_webhook(self, signal: Dict) -> bool:
        """发送 Webhook"""
        if not self.webhook_config['enabled']:
            return False
        
        try:
            response = requests.post(
                self.webhook_config['url'],
                json=signal,
                headers=self.webhook_config['headers'],
                timeout=5
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Webhook 发送失败: {e}")
            return False
    
    def configure_email(self, smtp_server: str, smtp_port: int, username: str, password: str, receivers: List[str]):
        """配置邮件"""
        self.email_config = {
            'enabled': True,
            'smtp_server': smtp_server,
            'smtp_port': smtp_port,
            'username': username,
            'password': password,
            'receivers': receivers
        }
    
    def configure_webhook(self, url: str, headers: Dict = None):
        """配置 Webhook"""
        self.webhook_config = {
            'enabled': True,
            'url': url,
            'headers': headers or {}
        }
    
    def get_history(self, limit: int = 20) -> List[Dict]:
        """获取信号历史"""
        return self.signal_history[-limit:]
    
    def test_email(self) -> bool:
        """测试邮件配置"""
        if not self.email_config['enabled']:
            return False
        test_signal = {
            'symbol': 'TEST',
            'name': '测试',
            'action': 'TEST',
            'price': 0,
            'reason': '测试邮件',
            'timestamp': datetime.now().isoformat()
        }
        return self._send_email(test_signal)


# 全局实例
signal_pusher = SignalPusher()


class SignalMonitor:
    """信号监控器 - 后台监控并推送信号"""
    
    def __init__(self):
        self.monitoring = False
        self.monitor_thread = None
        self.last_signals = {}
    
    def start_monitoring(self, check_interval: int = 10):
        """启动监控"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, args=(check_interval,), daemon=True)
        self.monitor_thread.start()
        print(f"✅ 信号监控已启动 (检查间隔: {check_interval}秒)")
    
    def stop_monitoring(self):
        """停止监控"""
        self.monitoring = False
    
    def _monitor_loop(self, interval: int):
        """监控循环"""
        while self.monitoring:
            try:
                self._check_strategies()
            except Exception as e:
                print(f"监控检查失败: {e}")
            time.sleep(interval)
    
    def _check_strategies(self):
        """检查策略信号"""
        from data.global_snapshot import global_snapshot
        from quant.strategy_library import get_strategy
        
        snapshot = global_snapshot.get_snapshot()
        if snapshot is None:
            return
        
        # 监控热门股票
        watchlist = ['600519', '000858', '002594', '300750', '000333']
        strategies = ['MA', 'RSI']
        
        for symbol in watchlist:
            stock_data = snapshot[snapshot['symbol'] == symbol]
            if stock_data.empty:
                continue
            
            name = stock_data['name'].iloc[0]
            price = stock_data['price'].iloc[0]
            
            for strategy_name in strategies:
                strategy = get_strategy(strategy_name)
                if not strategy:
                    continue
                
                # 获取历史数据
                from data.history_manager import history_manager
                from datetime import datetime, timedelta
                
                end_date = datetime.now().strftime('%Y-%m-%d')
                start_date = (datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d')
                df = history_manager.get_kline(symbol, start_date, end_date)
                
                if df is None or df.empty:
                    continue
                
                signal = strategy.generate_signal(df)
                signal_key = f"{symbol}_{strategy_name}"
                
                if signal and signal.get('action') != 'HOLD':
                    current_signal = signal.get('action')
                    last_signal = self.last_signals.get(signal_key, {}).get('action')
                    
                    # 只在信号变化时推送
                    if current_signal != last_signal:
                        signal_obj = Signal(
                            symbol=symbol,
                            name=name,
                            action=current_signal,
                            price=price,
                            reason=signal.get('reason', '策略信号'),
                            timestamp=datetime.now().isoformat(),
                            strategy=strategy_name
                        )
                        signal_pusher.push_signal(signal_obj)
                        
                        self.last_signals[signal_key] = {
                            'action': current_signal,
                            'timestamp': datetime.now().isoformat()
                        }
    
    def add_to_watchlist(self, symbol: str):
        """添加到监控列表"""
        # 实现监控列表管理
        pass


signal_monitor = SignalMonitor()
