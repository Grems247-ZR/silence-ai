"""
全局市场快照管理
后台线程定时更新，前端直接读取内存，毫秒级响应
"""

import threading
import time
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Optional, Dict, List


class GlobalMarketSnapshot:
    """全局市场快照管理器"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        
        self.snapshot = None          # DataFrame 存储全市场数据
        self.last_update = None       # 最后更新时间
        self.update_count = 0         # 更新次数
        self.is_updating = False      # 是否正在更新
        self.update_interval = 15     # 更新间隔（秒）
        
        # 后台更新线程
        self._thread = None
        self._running = False
        
        print("📊 全局市场快照管理器初始化完成")
    
    def start_background_update(self):
        """启动后台更新线程"""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._background_updater, daemon=True)
        self._thread.start()
        print("🚀 后台更新线程已启动 (每15秒)")
    
    def stop_background_update(self):
        """停止后台更新"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
    
    def _background_updater(self):
        """后台更新任务"""
        from data.realtime import data_realtime
        
        while self._running:
            try:
                # 获取最新快照
                df = data_realtime.get_all_market_snapshot(force_refresh=True)
                
                if df is not None and len(df) > 0:
                    with self._lock:
                        self.snapshot = df
                        self.last_update = datetime.now()
                        self.update_count += 1
                    
                    # 静默更新，不打印过多日志
                    if self.update_count % 4 == 0:  # 每分钟打印一次
                        print(f"✅ 快照已更新: {len(df)} 只股票, 时间: {self.last_update.strftime('%H:%M:%S')}")
                else:
                    print(f"⚠ 第{self.update_count+1}次更新失败，使用缓存数据")
                    
            except Exception as e:
                print(f"❌ 后台更新异常: {e}")
            
            # 等待下次更新
            time.sleep(self.update_interval)
    
    def get_snapshot(self) -> Optional[pd.DataFrame]:
        """获取当前快照（线程安全）"""
        with self._lock:
            if self.snapshot is not None:
                return self.snapshot.copy()
            return None
    
    def get_stock(self, symbol: str) -> Optional[Dict]:
        """获取单只股票数据"""
        with self._lock:
            if self.snapshot is not None:
                result = self.snapshot[self.snapshot['symbol'] == symbol]
                if not result.empty:
                    return result.iloc[0].to_dict()
        return None
    
    def get_stats(self) -> Dict:
        """获取快照统计信息"""
        with self._lock:
            if self.snapshot is not None:
                return {
                    'total': len(self.snapshot),
                    'last_update': self.last_update.strftime('%Y-%m-%d %H:%M:%S') if self.last_update else None,
                    'update_count': self.update_count,
                    'is_running': self._running
                }
            return {
                'total': 0,
                'last_update': None,
                'update_count': self.update_count,
                'is_running': self._running
            }


# 全局单例
global_snapshot = GlobalMarketSnapshot()
