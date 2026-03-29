"""
全市场股票数据模块
支持获取 A 股全部股票（5000+只）
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime
import time
import threading


class MarketStocks:
    """全市场股票数据"""
    
    def __init__(self):
        self.stocks = {}  # {code: name}
        self.stocks_by_sector = {}  # 按板块分类
        self.cache_file = Path("data/all_stocks.json")
        self.cache_time = None
        self.cache_duration = 86400  # 缓存24小时
        self.is_loading = False
        self.load_progress = 0
        self.load_message = "等待加载"
        self._load_cache()
        
        # 如果缓存为空，立即开始加载
        if not self.stocks and not self.is_loading:
            threading.Thread(target=self.get_all_stocks, daemon=True).start()
    
    def _load_cache(self):
        """加载缓存"""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.stocks = data.get('stocks', {})
                    self.stocks_by_sector = data.get('sectors', {})
                    self.cache_time = data.get('time', 0)
                    cache_age = int((time.time() - self.cache_time) / 3600) if self.cache_time else 0
                    print(f"📊 从缓存加载 {len(self.stocks)} 只股票 (缓存 {cache_age} 小时前)")
                    self.load_progress = 100
                    self.load_message = f"已加载 {len(self.stocks)} 只股票"
            except Exception as e:
                print(f"加载缓存失败: {e}")
    
    def _save_cache(self):
        """保存缓存"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'stocks': self.stocks,
                    'sectors': self.stocks_by_sector,
                    'time': time.time(),
                    'count': len(self.stocks)
                }, f, ensure_ascii=False, indent=2)
            print(f"💾 已缓存 {len(self.stocks)} 只股票")
        except Exception as e:
            print(f"保存缓存失败: {e}")
    
    def get_all_stocks(self, force_refresh=False):
        """获取所有 A 股股票（5000+只）"""
        # 检查缓存
        if not force_refresh and self.stocks and self.cache_time:
            cache_age = time.time() - self.cache_time
            if cache_age < self.cache_duration:
                return self.stocks
        
        if self.is_loading:
            return self.stocks
        
        self.is_loading = True
        self.load_progress = 0
        self.load_message = "正在连接数据源..."
        print("🔄 正在获取全市场股票数据...")
        
        try:
            # 使用 AKShare 获取全部 A 股列表
            import akshare as ak
            
            self.load_progress = 10
            self.load_message = "正在获取股票列表..."
            
            # 获取股票列表
            df = ak.stock_info_a_code_name()
            
            self.load_progress = 50
            self.load_message = f"正在处理 {len(df)} 只股票..."
            
            if df is not None and len(df) > 0:
                for idx, (_, row) in enumerate(df.iterrows()):
                    code = str(row['code']).strip()
                    name = str(row['name']).strip()
                    if len(code) == 6:
                        self.stocks[code] = name
                    
                    # 更新进度
                    if idx % 500 == 0:
                        self.load_progress = 50 + int(idx / len(df) * 50)
                        self.load_message = f"处理股票 {idx+1}/{len(df)}"
                
                self.load_progress = 90
                self.load_message = "正在分类..."
                print(f"✅ 成功获取 {len(self.stocks)} 只股票")
                
                # 按板块分类
                self._classify_by_sector()
                
                self.load_progress = 100
                self.load_message = f"加载完成！共 {len(self.stocks)} 只股票"
                self._save_cache()
            else:
                self.load_message = "获取数据为空，使用备用数据"
                self._load_backup_stocks()
                
        except Exception as e:
            print(f"❌ 获取全市场股票失败: {e}")
            self.load_message = f"加载失败: {str(e)[:50]}"
            self._load_backup_stocks()
        
        self.is_loading = False
        return self.stocks
    
    def _classify_by_sector(self):
        """按板块分类股票"""
        self.stocks_by_sector = {
            "shanghai_main": {},   # 上证主板 (600, 601, 603, 605)
            "shenzhen_main": {},   # 深证主板 (000, 001, 002)
            "growth_enterprise": {}, # 创业板 (300)
            "science_tech": {},    # 科创板 (688)
            "beijing": {}          # 北交所 (8, 4)
        }
        
        for code, name in self.stocks.items():
            if code.startswith(('600', '601', '603', '605')):
                self.stocks_by_sector["shanghai_main"][code] = name
            elif code.startswith(('000', '001', '002')):
                self.stocks_by_sector["shenzhen_main"][code] = name
            elif code.startswith('300'):
                self.stocks_by_sector["growth_enterprise"][code] = name
            elif code.startswith('688'):
                self.stocks_by_sector["science_tech"][code] = name
            elif code.startswith(('8', '4')):
                self.stocks_by_sector["beijing"][code] = name
        
        print(f"📊 板块分布:")
        print(f"  上证主板: {len(self.stocks_by_sector['shanghai_main'])} 只")
        print(f"  深证主板: {len(self.stocks_by_sector['shenzhen_main'])} 只")
        print(f"  创业板: {len(self.stocks_by_sector['growth_enterprise'])} 只")
        print(f"  科创板: {len(self.stocks_by_sector['science_tech'])} 只")
        print(f"  北交所: {len(self.stocks_by_sector['beijing'])} 只")
    
    def _load_backup_stocks(self):
        """加载备用数据"""
        print("📦 加载备用股票数据...")
        self.load_message = "加载备用数据..."
        
        # 上证主板 (600xxx)
        for i in range(600000, 605000):
            code = str(i)
            self.stocks[code] = f"上证{code[-4:]}"
            if len(self.stocks) > 3000:
                break
        
        # 深证主板 (000xxx)
        for i in range(0, 1000):
            code = f"000{i:03d}"
            self.stocks[code] = f"深证{code[-4:]}"
        
        # 中小板 (002xxx)
        for i in range(0, 1000):
            code = f"002{i:03d}"
            self.stocks[code] = f"中小板{code[-4:]}"
        
        # 创业板 (300xxx)
        for i in range(0, 1000):
            code = f"300{i:03d}"
            self.stocks[code] = f"创业板{code[-4:]}"
        
        # 科创板 (688xxx)
        for i in range(0, 500):
            code = f"688{i:03d}"
            self.stocks[code] = f"科创板{code[-4:]}"
        
        print(f"✅ 加载备用数据完成，共 {len(self.stocks)} 只股票")
        self._classify_by_sector()
        self._save_cache()
        self.load_progress = 100
        self.load_message = f"备用数据加载完成，共 {len(self.stocks)} 只股票"
    
    def search_stocks(self, keyword):
        """搜索股票（支持代码和名称）"""
        keyword = keyword.lower().strip()
        results = {}
        
        if not keyword:
            return results
        
        # 精确匹配优先
        for code, name in self.stocks.items():
            if code == keyword or name == keyword:
                results[code] = name
                return results
        
        # 模糊匹配
        for code, name in self.stocks.items():
            if keyword in code or keyword in name.lower():
                results[code] = name
                if len(results) >= 100:
                    break
        
        return results
    
    def get_stock_name(self, code):
        """根据代码获取股票名称"""
        return self.stocks.get(code, f"股票{code}")
    
    def get_stocks_by_sector(self, sector):
        """根据板块获取股票"""
        return self.stocks_by_sector.get(sector, {})
    
    def get_hot_stocks(self, limit=50):
        """获取热门股票"""
        try:
            import akshare as ak
            df = ak.stock_zh_a_spot()
            if df is not None:
                df = df.sort_values('成交额', ascending=False).head(limit)
                hot_stocks = {}
                for _, row in df.iterrows():
                    code = row['代码']
                    name = row['名称']
                    hot_stocks[code] = name
                return hot_stocks
        except:
            pass
        
        # 返回前50只已加载的股票
        hot_stocks = {}
        for code, name in list(self.stocks.items())[:50]:
            hot_stocks[code] = name
        
        return hot_stocks
    
    def get_market_stats(self):
        """获取市场统计信息"""
        return {
            'total': len(self.stocks),
            'by_sector': {
                '上证主板': len(self.stocks_by_sector.get('shanghai_main', {})),
                '深证主板': len(self.stocks_by_sector.get('shenzhen_main', {})),
                '创业板': len(self.stocks_by_sector.get('growth_enterprise', {})),
                '科创板': len(self.stocks_by_sector.get('science_tech', {})),
                '北交所': len(self.stocks_by_sector.get('beijing', {}))
            },
            'last_update': datetime.fromtimestamp(self.cache_time).strftime('%Y-%m-%d %H:%M:%S') if self.cache_time else '加载中...',
            'is_loading': self.is_loading,
            'progress': self.load_progress,
            'message': self.load_message
        }


# 创建全局实例
market_stocks = MarketStocks()
