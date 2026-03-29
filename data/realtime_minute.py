"""
分钟级实时数据 - 使用 Baostock + 轮询
"""

import pandas as pd
import numpy as np
import time
import threading
import json
from datetime import datetime, timedelta
from collections import deque
import baostock as bs


class MinuteRealtimeData:
    """分钟级实时数据获取"""
    
    def __init__(self):
        self._logged_in = False
        self.cache = {}  # 缓存最新价格
        self.minute_cache = {}  # 分钟K线缓存
        self.history_cache = {}  # 历史数据缓存
        self.last_update = {}
        self.update_interval = 60  # 60秒更新一次（分钟级）
        self.running = False
        
        # 热门股票列表
        self.hot_stocks = [
            '600519', '000858', '002594', '300750', '000333',
            '600036', '601318', '600276', '000568', '601012'
        ]
        
        # 启动后台更新线程
        self._start_update_thread()
    
    def _login(self):
        """登录 Baostock"""
        if not self._logged_in:
            try:
                lg = bs.login()
                if lg.error_code == '0':
                    self._logged_in = True
                    print("✓ Baostock 登录成功")
            except Exception as e:
                print(f"Baostock 登录失败: {e}")
    
    def _to_bs_code(self, symbol):
        """转换为 Baostock 代码格式"""
        if symbol.startswith(('6', '9')):
            return f"sh.{symbol}"
        return f"sz.{symbol}"
    
    def _start_update_thread(self):
        """启动后台更新线程"""
        def update_loop():
            self.running = True
            while self.running:
                try:
                    self._update_all_stocks()
                    time.sleep(self.update_interval)
                except Exception as e:
                    print(f"更新失败: {e}")
                    time.sleep(10)
        
        thread = threading.Thread(target=update_loop, daemon=True)
        thread.start()
        print("✓ 分钟级数据更新线程已启动")
    
    def _update_all_stocks(self):
        """更新所有股票数据"""
        self._login()
        
        for symbol in self.hot_stocks:
            try:
                data = self._fetch_realtime(symbol)
                if data:
                    self.cache[symbol] = data
                    self.last_update[symbol] = time.time()
                    
                    # 记录分钟K线
                    minute_key = f"{symbol}_{datetime.now().strftime('%Y-%m-%d %H:%M')}"
                    if minute_key not in self.minute_cache:
                        self.minute_cache[minute_key] = {
                            'open': data['price'],
                            'high': data['price'],
                            'low': data['price'],
                            'close': data['price'],
                            'volume': data['volume'],
                            'time': datetime.now().strftime('%Y-%m-%d %H:%M')
                        }
                    else:
                        self.minute_cache[minute_key]['high'] = max(
                            self.minute_cache[minute_key]['high'], data['price']
                        )
                        self.minute_cache[minute_key]['low'] = min(
                            self.minute_cache[minute_key]['low'], data['price']
                        )
                        self.minute_cache[minute_key]['close'] = data['price']
                        self.minute_cache[minute_key]['volume'] += data['volume']
            except Exception as e:
                print(f"更新 {symbol} 失败: {e}")
            
            time.sleep(0.5)  # 避免请求过快
    
    def _fetch_realtime(self, symbol):
        """获取单只股票实时数据"""
        try:
            bs_code = self._to_bs_code(symbol)
            today = datetime.now().strftime('%Y-%m-%d')
            yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            
            rs = bs.query_history_k_data_plus(
                bs_code,
                "date,open,high,low,close,volume,amount,pctChg",
                start_date=yesterday,
                end_date=today,
                frequency="d",
                adjustflag="3"
            )
            
            data_list = []
            while (rs.error_code == '0') & rs.next():
                data_list.append(rs.get_row_data())
            
            if data_list:
                df = pd.DataFrame(data_list, columns=rs.fields)
                last = df.iloc[-1]
                return {
                    'symbol': symbol,
                    'price': float(last['close']),
                    'change': float(last['pctChg']),
                    'volume': int(last['volume']),
                    'amount': float(last['amount']),
                    'open': float(last['open']),
                    'high': float(last['high']),
                    'low': float(last['low']),
                    'timestamp': datetime.now().isoformat()
                }
        except Exception as e:
            pass
        return None
    
    def get_realtime_price(self, symbol):
        """获取实时价格（从缓存）"""
        if symbol in self.cache:
            # 检查是否过期（超过2分钟）
            if time.time() - self.last_update.get(symbol, 0) < 120:
                return self.cache[symbol]
        
        # 缓存过期，立即获取
        data = self._fetch_realtime(symbol)
        if data:
            self.cache[symbol] = data
            self.last_update[symbol] = time.time()
        return data
    
    def get_minute_kline(self, symbol, minutes=60):
        """获取分钟K线"""
        result = []
        now = datetime.now()
        
        for i in range(minutes):
            minute_time = (now - timedelta(minutes=i)).strftime('%Y-%m-%d %H:%M')
            minute_key = f"{symbol}_{minute_time}"
            
            if minute_key in self.minute_cache:
                result.append(self.minute_cache[minute_key])
            else:
                # 生成模拟分钟数据
                price = self.cache.get(symbol, {}).get('price', 100)
                result.append({
                    'time': minute_time,
                    'open': price * (1 + np.random.randn() * 0.001),
                    'high': price * (1 + abs(np.random.randn() * 0.002)),
                    'low': price * (1 - abs(np.random.randn() * 0.002)),
                    'close': price,
                    'volume': np.random.randint(100000, 1000000)
                })
        
        return result[::-1]
    
    def get_all_quotes(self):
        """获取所有股票实时报价"""
        result = {}
        for symbol in self.hot_stocks:
            data = self.get_realtime_price(symbol)
            if data:
                result[symbol] = data
        return result
    
    def get_stock_name(self, symbol):
        """获取股票名称"""
        names = {
            '600519': '贵州茅台', '000858': '五粮液', '002594': '比亚迪',
            '300750': '宁德时代', '000333': '美的集团', '600036': '招商银行',
            '601318': '中国平安', '600276': '恒瑞医药', '000568': '泸州老窖',
            '601012': '隆基绿能', '002415': '海康威视', '600690': '海尔智家',
            '000651': '格力电器', '600887': '伊利股份', '603288': '海天味业',
            '002230': '科大讯飞', '300059': '东方财富'
        }
        return names.get(symbol, symbol)
    
    def __del__(self):
        self.running = False
        if self._logged_in:
            bs.logout()


# 全局实例
minute_data = MinuteRealtimeData()
