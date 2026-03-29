"""
全市场智能选股器
"""

import pandas as pd
import numpy as np
import time
import json
from pathlib import Path
import threading


class MarketScreener:
    """全市场智能选股器"""
    
    def __init__(self):
        self.results = []
        self.last_update = None
        self.is_updating = False
        self.cache_file = Path("data/screen_cache.json")
        self._load_cache()
    
    def _load_cache(self):
        """加载缓存"""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.results = data.get('results', [])
                    self.last_update = data.get('last_update')
            except:
                pass
    
    def _save_cache(self):
        """保存缓存"""
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump({
                'results': self.results,
                'last_update': time.time()
            }, f, ensure_ascii=False, indent=2)
    
    def screen_all_stocks(self, force=False):
        """全市场选股"""
        if not force and self.results and self.last_update:
            if time.time() - self.last_update < 1800:  # 30分钟缓存
                return self.results
        
        if self.is_updating:
            return self.results
        
        self.is_updating = True
        print("🔍 开始全市场智能选股...")
        
        try:
            import akshare as ak
            
            # 获取实时行情
            df = ak.stock_zh_a_spot()
            
            if df is not None and len(df) > 0:
                self._screen_from_df(df)
                self.last_update = time.time()
                self._save_cache()
                print(f"✅ 选股完成，筛选出 {len(self.results)} 只潜力股")
            else:
                print("⚠ 获取数据失败")
                
        except Exception as e:
            print(f"❌ 选股失败: {e}")
        
        self.is_updating = False
        return self.results
    
    def _screen_from_df(self, df):
        """从DataFrame筛选"""
        results = []
        
        for _, row in df.iterrows():
            try:
                code = str(row['代码']).strip()
                name = str(row['名称']).strip()
                
                # 过滤ST、退市
                if 'ST' in name or '退' in name:
                    continue
                
                # 获取数据
                price = float(row['最新价']) if row['最新价'] else 0
                change = float(row['涨跌幅']) if row['涨跌幅'] else 0
                volume = int(row['成交量']) if row['成交量'] else 0
                amount = float(row['成交额']) if row['成交额'] else 0
                
                if price <= 0:
                    continue
                
                # 计算评分
                score = self._calculate_score(price, change, volume, amount)
                
                if score >= 60:
                    results.append({
                        'symbol': code,
                        'name': name,
                        'price': round(price, 2),
                        'change': round(change, 2),
                        'volume': volume,
                        'amount': amount,
                        'score': round(score, 1),
                        'reason': self._get_reason(change, amount),
                        'rating': self._get_rating(score)
                    })
            except:
                continue
        
        results.sort(key=lambda x: x['score'], reverse=True)
        self.results = results[:100]
    
    def _calculate_score(self, price, change, volume, amount):
        """计算综合评分"""
        score = 50
        
        # 涨跌幅 (30分)
        if change > 5:
            score += 25
        elif change > 2:
            score += 20
        elif change > 0:
            score += 15
        elif change > -2:
            score += 10
        else:
            score += 5
        
        # 成交额 (25分)
        amount_yi = amount / 100000000
        if amount_yi > 10:
            score += 25
        elif amount_yi > 5:
            score += 20
        elif amount_yi > 2:
            score += 15
        elif amount_yi > 1:
            score += 10
        else:
            score += 5
        
        # 价格区间 (15分)
        if 10 <= price <= 50:
            score += 15
        elif 5 <= price <= 100:
            score += 10
        
        return min(100, max(0, score))
    
    def _get_reason(self, change, amount):
        """生成推荐理由"""
        reasons = []
        if change > 3:
            reasons.append(f"强势上涨{change:.1f}%")
        elif change > 0:
            reasons.append(f"稳步上涨{change:.1f}%")
        
        amount_yi = amount / 100000000
        if amount_yi > 10:
            reasons.append("成交额超10亿，资金关注度高")
        elif amount_yi > 5:
            reasons.append("成交活跃")
        
        return "；".join(reasons) if reasons else "技术形态良好"
    
    def _get_rating(self, score):
        if score >= 85:
            return "强烈推荐"
        elif score >= 75:
            return "推荐"
        elif score >= 65:
            return "关注"
        else:
            return "中性"
    
    def get_recommendations(self, limit=20):
        return self.results[:limit]


market_screener = MarketScreener()
