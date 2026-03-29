#!/usr/bin/env python
"""
量化交易AI Agent - 主程序
"""

import time
import schedule
from datetime import datetime
import json
from pathlib import Path

from src.core.orchestrator import Orchestrator
from src.core.data_feed import data_feed
from src.brokers.base import broker
from src.core.risk_manager import risk_manager
from src.strategies.base import SimpleMAStrategy, MeanReversionStrategy


class TradingSystem:
    """交易系统主类"""
    
    def __init__(self):
        self.orchestrator = Orchestrator()
        self.running = False
        self.strategies = []
        self._load_strategies()
    
    def _load_strategies(self):
        """加载策略"""
        # 为不同股票加载策略
        stocks = ['600519', '002594', '300750']
        for stock in stocks:
            self.strategies.append({
                'symbol': stock,
                'strategy': SimpleMAStrategy(f"MA_{stock}", fast=5, slow=20)
            })
            self.strategies.append({
                'symbol': stock,
                'strategy': MeanReversionStrategy(f"MR_{stock}", lookback=20, threshold=2)
            })
        print(f"已加载 {len(self.strategies)} 个策略")
    
    def run_strategies(self):
        """运行所有策略"""
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 运行策略检查...")
        
        # 获取最新数据
        for strategy_config in self.strategies:
            symbol = strategy_config['symbol']
            strategy = strategy_config['strategy']
            
            # 获取当前价格作为模拟K线
            price = data_feed.get_current_price(symbol)
            if price:
                bar = {'close': price, 'price': price}
                signal = strategy.on_bar(symbol, bar)
                
                if signal:
                    print(f"  {strategy.name} 产生信号: {signal}")
                    self.execute_signal(signal)
    
    def execute_signal(self, signal):
        """执行交易信号"""
        # 获取账户信息
        account = broker.get_account()
        
        # 风控检查
        ok, msg = risk_manager.check_order(signal, account)
        if not ok:
            print(f"  风控拒绝: {msg}")
            return
        
        # 执行下单
        order = broker.place_order(signal)
        if order['status'] == 'filled':
            risk_manager.record_trade(order)
            print(f"  订单成交: {order}")
    
    def manual_trade(self, instruction):
        """人工交易指令"""
        result = self.orchestrator.process_sync(instruction)
        if result['success']:
            print(f"解析成功: {result['data']}")
            # 执行交易
            order = {
                'action': result['data']['action'],
                'symbol': result['data']['symbol'],
                'quantity': result['data']['quantity'],
                'price': result['data']['limit_price']
            }
            self.execute_signal(order)
        else:
            print(f"解析失败: {result['error']}")
    
    def show_status(self):
        """显示状态"""
        account = broker.get_account()
        print("\n" + "=" * 60)
        print(f"账户状态 [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]")
        print("=" * 60)
        print(f"现金: {account['cash']:.2f}")
        print(f"总资产: {account['total_value']:.2f}")
        print(f"盈亏: {account['pnl']:.2f} ({account['pnl_percent']:.2f}%)")
        print("\n持仓:")
        for symbol, qty in account['positions'].items():
            price = data_feed.get_current_price(symbol)
            value = price * qty if price else 0
            print(f"  {symbol}: {qty}股, 市值: {value:.2f}")
        print("=" * 60)
        
        # 显示最近交易
        trades = broker.get_trades(5)
        if trades:
            print("\n最近交易:")
            for t in trades[-5:]:
                print(f"  {t['timestamp'][:19]} {t['type']} {t['symbol']} {t['quantity']}股 @ {t['price']}")
    
    def start(self):
        """启动系统"""
        print("=" * 60)
        print("量化交易AI Agent 启动")
        print("=" * 60)
        
        self.running = True
        
        # 定时任务
        schedule.every(5).seconds.do(self.run_strategies)
        schedule.every(30).seconds.do(self.show_status)
        
        print("\n系统已启动，按 Ctrl+C 停止")
        print("支持的指令格式: '买入 茅台 100股' 或 '当茅台跌破1400时买入100股'")
        
        # 交互式命令行
        import threading
        def input_thread():
            while self.running:
                try:
                    instruction = input("\n> ")
                    if instruction.lower() in ['exit', 'quit']:
                        self.running = False
                        break
                    self.manual_trade(instruction)
                except EOFError:
                    break
                except KeyboardInterrupt:
                    self.running = False
                    break
        
        thread = threading.Thread(target=input_thread, daemon=True)
        thread.start()
        
        # 主循环
        try:
            while self.running:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        
        print("\n系统已停止")
        self.show_status()


if __name__ == "__main__":
    system = TradingSystem()
    system.start()
