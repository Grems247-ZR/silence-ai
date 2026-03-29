"""
智能请求调度器
控制请求频率，避免被限制
"""

import time
import threading
from collections import deque
from datetime import datetime


class RequestScheduler:
    """请求调度器"""
    
    def __init__(self):
        self.request_history = deque(maxlen=100)
        self.lock = threading.Lock()
        self.stats = {
            'total_requests': 0,
            'successful': 0,
            'failed': 0,
            'rate_limited': 0
        }
    
    def can_request(self, source_name, rate_limit):
        """检查是否可以发起请求"""
        with self.lock:
            now = time.time()
            
            # 统计最近1秒的请求数
            recent = [t for t in self.request_history if now - t < 1]
            
            if len(recent) >= rate_limit:
                self.stats['rate_limited'] += 1
                return False
            
            return True
    
    def record_request(self, success=True):
        """记录请求"""
        with self.lock:
            self.request_history.append(time.time())
            self.stats['total_requests'] += 1
            if success:
                self.stats['successful'] += 1
            else:
                self.stats['failed'] += 1
    
    def get_stats(self):
        """获取统计信息"""
        return self.stats
    
    def wait_if_needed(self, source_name, rate_limit):
        """如果需要，等待后继续"""
        with self.lock:
            now = time.time()
            recent = [t for t in self.request_history if now - t < 1]
            
            if len(recent) >= rate_limit:
                wait_time = 1 - (now - recent[0])
                if wait_time > 0:
                    time.sleep(wait_time)
                    return True
            
            return False


# 全局调度器
scheduler = RequestScheduler()
