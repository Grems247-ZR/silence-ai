"""
智能选股器 - 向量化计算，毫秒级完成全市场扫描
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional


class MarketScreener:
    """全市场扫描评分器 - 向量化运算"""
    
    @staticmethod
    def screen(df: pd.DataFrame, top_n: int = 20, min_score: int = 0) -> List[Dict]:
        """
        全市场智能选股
        
        Args:
            df: 全市场数据 DataFrame
            top_n: 返回前N只股票
            min_score: 最低分数过滤
        
        Returns:
            推荐股票列表
        """
        if df is None or df.empty:
            return []
        
        # 复制数据，避免修改原数据
        target = df.copy()
        
        # ========== 数据清洗 ==========
        # 过滤ST股票
        target = target[~target['name'].str.contains('ST|退|S', na=False)]
        
        # 过滤成交额过小的股票（小于1000万）
        target = target[target['amount'] > 10000000]
        
        # 过滤价格过低的股票
        target = target[target['price'] > 1]
        
        if target.empty:
            return []
        
        # ========== 多维度打分算法（向量化） ==========
        
        # 1. 趋势强度分 (0-100)
        # 涨幅在 2%~7% 之间得分最高，超过10%或下跌得分降低
        pct = target['pct_change'].clip(-10, 10)
        target['score_trend'] = 100 - abs(pct - 4) * 8
        target['score_trend'] = target['score_trend'].clip(0, 100)
        
        # 2. 资金热度分 (0-100)
        # 成交额对数化处理，大市值高流动性加分
        target['score_volume'] = np.log1p(target['amount'] / 1e8) * 15
        target['score_volume'] = target['score_volume'].clip(0, 100)
        
        # 3. 价格位置分 (0-100)
        # 当前价格在当日高低位的位置，靠近高点说明分时走势强
        price_range = target['high'] - target['low']
        price_range = price_range.replace(0, 0.01)  # 避免除零
        target['pos'] = (target['price'] - target['low']) / price_range
        target['score_pos'] = target['pos'] * 100
        
        # 4. 换手率活跃分 (0-100)
        # 换手率适中最好，太高太低都不好
        turnover = target.get('turnover', pd.Series([0] * len(target)))
        target['score_turnover'] = 100 - abs(turnover - 5) * 8
        target['score_turnover'] = target['score_turnover'].clip(0, 100)
        
        # ========== 综合评分 ==========
        target['total_score'] = (
            target['score_trend'] * 0.40 +      # 趋势权重 40%
            target['score_volume'] * 0.30 +     # 资金权重 30%
            target['score_pos'] * 0.20 +        # 位置权重 20%
            target['score_turnover'] * 0.10     # 活跃权重 10%
        )
        
        # 过滤低分股票
        if min_score > 0:
            target = target[target['total_score'] >= min_score]
        
        # 排序
        target = target.sort_values('total_score', ascending=False).head(top_n)
        
        # ========== 生成推荐结果 ==========
        results = []
        for _, row in target.iterrows():
            # 生成推荐理由
            reason = []
            if row['pct_change'] > 3:
                reason.append(f"强势上涨{row['pct_change']:.1f}%")
            elif row['pct_change'] > 0:
                reason.append(f"稳步上涨{row['pct_change']:.1f}%")
            
            amount_yi = row['amount'] / 100000000
            if amount_yi > 10:
                reason.append(f"成交额{amount_yi:.0f}亿")
            
            if row['pos'] > 0.8:
                reason.append("分时强势")
            
            if not reason:
                reason.append("技术形态良好")
            
            # 评级
            score = row['total_score']
            if score >= 85:
                rating = "强烈推荐"
            elif score >= 75:
                rating = "推荐"
            elif score >= 65:
                rating = "关注"
            else:
                rating = "中性"
            
            results.append({
                "symbol": row['symbol'],
                "name": row['name'],
                "price": round(row['price'], 2),
                "change": round(row['pct_change'], 2),
                "score": int(score),
                "rating": rating,
                "reason": "；".join(reason),
                "amount": row['amount'],
                "volume": row['volume'],
                "pos": round(row['pos'], 2)
            })
        
        return results
    
    @staticmethod
    def get_hot_stocks(df: pd.DataFrame, limit: int = 20) -> List[Dict]:
        """获取热门股票（按成交额排序）"""
        if df is None or df.empty:
            return []
        
        target = df.copy()
        target = target[~target['name'].str.contains('ST|退', na=False)]
        target = target.nlargest(limit, 'amount')
        
        results = []
        for _, row in target.iterrows():
            results.append({
                "symbol": row['symbol'],
                "name": row['name'],
                "price": round(row['price'], 2),
                "change": round(row['pct_change'], 2),
                "amount": row['amount']
            })
        
        return results
    
    @staticmethod
    def get_top_gainers(df: pd.DataFrame, limit: int = 20) -> List[Dict]:
        """获取涨幅榜"""
        if df is None or df.empty:
            return []
        
        target = df.copy()
        target = target[~target['name'].str.contains('ST|退', na=False)]
        target = target.nlargest(limit, 'pct_change')
        
        results = []
        for _, row in target.iterrows():
            results.append({
                "symbol": row['symbol'],
                "name": row['name'],
                "price": round(row['price'], 2),
                "change": round(row['pct_change'], 2),
                "amount": row['amount']
            })
        
        return results
    
    @staticmethod
    def search_stocks(df: pd.DataFrame, keyword: str) -> List[Dict]:
        """搜索股票"""
        if df is None or df.empty or not keyword:
            return []
        
        keyword_lower = keyword.lower()
        mask = (df['symbol'].str.contains(keyword_lower, na=False) |
                df['name'].str.contains(keyword_lower, na=False))
        
        results = []
        for _, row in df[mask].head(20).iterrows():
            results.append({
                "symbol": row['symbol'],
                "name": row['name'],
                "price": round(row['price'], 2),
                "change": round(row['pct_change'], 2)
            })
        
        return results


market_screener = MarketScreener()
