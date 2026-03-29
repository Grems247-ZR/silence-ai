"""
多数据源实时数据获取
支持多个数据源轮换，避免被限制
"""

import time
import random
import threading
from datetime import datetime
import pandas as pd


class MultiSourceData:
    """多数据源数据获取器"""
    
    def __init__(self):
        self.data_sources = []
        self.current_source = 0
        self.request_count = {}
        self.last_request_time = {}
        self.cache = {}
        self.cache_time = {}
        self.cache_duration = 30  # 缓存30秒
        
        # 初始化数据源
        self._init_sources()
        
        # 启动后台更新线程
        self.background_update = False
        self._start_background_update()
    
    def _init_sources(self):
        """初始化多个数据源"""
        
        # 数据源1: AKShare (东方财富)
        try:
            import akshare as ak
            self.data_sources.append({
                'name': 'akshare',
                'type': 'akshare',
                'module': ak,
                'priority': 1,
                'rate_limit': 2,  # 每秒最多2次请求
                'last_request': 0
            })
            print("✓ 数据源1: AKShare 已加载")
        except:
            print("⚠ AKShare 未安装")
        
        # 数据源2: 新浪财经 (备用)
        self.data_sources.append({
            'name': 'sina',
            'type': 'sina',
            'priority': 2,
            'rate_limit': 5,
            'last_request': 0
        })
        
        # 数据源3: 腾讯财经 (备用)
        self.data_sources.append({
            'name': 'tencent',
            'type': 'tencent',
            'priority': 3,
            'rate_limit': 5,
            'last_request': 0
        })
        
        print(f"✓ 已加载 {len(self.data_sources)} 个数据源")
    
    def _start_background_update(self):
        """启动后台更新线程"""
        def update_loop():
            while True:
                try:
                    # 每30秒更新一次热门股票数据
                    time.sleep(30)
                    self._update_hot_stocks()
                except:
                    pass
        
        thread = threading.Thread(target=update_loop, daemon=True)
        thread.start()
    
    def _update_hot_stocks(self):
        """更新热门股票数据"""
        try:
            # 尝试获取热门股票
            hot_stocks = self._fetch_hot_stocks()
            if hot_stocks:
                self.cache['hot_stocks'] = hot_stocks
                self.cache_time['hot_stocks'] = time.time()
        except:
            pass
    
    def _fetch_hot_stocks(self):
        """获取热门股票列表"""
        source = self._get_available_source()
        
        if source['type'] == 'akshare':
            try:
                df = source['module'].stock_zh_a_spot()
                if df is not None and len(df) > 0:
                    # 按成交额排序
                    df_sorted = df.sort_values('成交额', ascending=False).head(100)
                    hot = []
                    for _, row in df_sorted.iterrows():
                        hot.append({
                            'symbol': str(row['代码']),
                            'name': row['名称'],
                            'price': float(row['最新价']),
                            'change': float(row['涨跌幅'])
                        })
                    return hot
            except:
                pass
        
        return None
    
    def _get_available_source(self):
        """获取可用的数据源"""
        # 轮换数据源
        for i in range(len(self.data_sources)):
            idx = (self.current_source + i) % len(self.data_sources)
            source = self.data_sources[idx]
            
            # 检查频率限制
            now = time.time()
            if now - source.get('last_request', 0) < 1.0 / source.get('rate_limit', 1):
                continue
            
            source['last_request'] = now
            self.current_source = (idx + 1) % len(self.data_sources)
            return source
        
        # 所有源都受限，返回第一个
        return self.data_sources[0]
    
    def get_realtime_price(self, symbol):
        """获取单只股票实时价格"""
        now = time.time()
        
        # 检查缓存
        if symbol in self.cache_time and now - self.cache_time[symbol] < self.cache_duration:
            return self.cache[symbol]
        
        # 尝试从不同数据源获取
        for source in self.data_sources:
            result = self._fetch_from_source(source, symbol)
            if result:
                self.cache[symbol] = result
                self.cache_time[symbol] = now
                return result
            
            # 短暂等待，避免请求过快
            time.sleep(0.1)
        
        # 所有源都失败，返回模拟数据
        return self._get_mock_price(symbol)
    
    def _fetch_from_source(self, source, symbol):
        """从指定数据源获取数据"""
        
        if source['type'] == 'akshare':
            try:
                df = source['module'].stock_zh_a_spot()
                if df is not None:
                    row = df[df['代码'] == symbol]
                    if not row.empty:
                        return {
                            'symbol': symbol,
                            'price': float(row['最新价'].iloc[0]),
                            'change': float(row['涨跌幅'].iloc[0]),
                            'volume': int(row['成交量'].iloc[0]),
                            'amount': float(row['成交额'].iloc[0]),
                            'open': float(row['今开'].iloc[0]),
                            'high': float(row['最高'].iloc[0]),
                            'low': float(row['最低'].iloc[0]),
                            'source': 'akshare'
                        }
            except:
                pass
        
        elif source['type'] == 'sina':
            # 新浪财经接口
            try:
                import requests
                url = f"https://hq.sinajs.cn/list={symbol}"
                headers = {'Referer': 'https://finance.sina.com.cn'}
                response = requests.get(url, headers=headers, timeout=5)
                
                if response.status_code == 200:
                    data = response.text
                    if data and '=' in data:
                        parts = data.split(',')
                        if len(parts) > 10:
                            return {
                                'symbol': symbol,
                                'price': float(parts[3]),
                                'change': float(parts[8]),
                                'volume': int(parts[9]),
                                'amount': float(parts[10]),
                                'source': 'sina'
                            }
            except:
                pass
        
        elif source['type'] == 'tencent':
            # 腾讯财经接口
            try:
                import requests
                url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
                params = {'param': f'{symbol},day,,,1'}
                response = requests.get(url, params=params, timeout=5)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('code') == 0:
                        kline = data.get('data', {}).get(symbol, {}).get('day', [])
                        if kline:
                            last = kline[-1]
                            return {
                                'symbol': symbol,
                                'price': float(last[2]),
                                'change': float(last[8]),
                                'volume': int(last[5]),
                                'amount': float(last[6]),
                                'source': 'tencent'
                            }
            except:
                pass
        
        return None
    
    def _get_mock_price(self, symbol):
        """生成模拟价格（降级方案）"""
        # 根据代码生成合理的价格
        code_num = int(symbol[-4:]) if symbol[-4:].isdigit() else 0
        base = 10 + (code_num % 90)
        
        return {
            'symbol': symbol,
            'price': round(base + (code_num % 20), 2),
            'change': round((code_num % 15) - 5, 2),
            'volume': (code_num % 1000000) + 1000000,
            'amount': ((code_num % 1000000) + 1000000) * base,
            'source': 'mock'
        }
    
    def get_all_realtime(self, limit=100):
        """获取多个股票实时数据"""
        # 先尝试从缓存获取热门股票
        if 'hot_stocks' in self.cache and time.time() - self.cache_time.get('hot_stocks', 0) < 60:
            return {s['symbol']: s for s in self.cache['hot_stocks'][:limit]}
        
        # 尝试获取真实数据
        source = self._get_available_source()
        
        if source['type'] == 'akshare':
            try:
                df = source['module'].stock_zh_a_spot()
                if df is not None:
                    result = {}
                    for _, row in df.head(limit).iterrows():
                        code = str(row['代码'])
                        result[code] = {
                            'symbol': code,
                            'name': row['名称'],
                            'price': float(row['最新价']),
                            'change': float(row['涨跌幅'])
                        }
                    return result
            except:
                pass
        
        # 返回模拟数据
        return self._get_mock_all(limit)
    
    def _get_mock_all(self, limit):
        """生成模拟数据"""
        result = {}
        for i in range(limit):
            code = f"60{i:04d}" if i < 1000 else f"30{i%1000:03d}"
            result[code] = {
                'symbol': code,
                'name': f"股票{code}",
                'price': round(10 + i % 100, 2),
                'change': round((i % 20) - 5, 2)
            }
        return result


# 全局实例
market_data = MultiSourceData()
