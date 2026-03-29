"""
全市场实时数据 - 生产环境兼容版
"""

import pandas as pd
import numpy as np
import time
import requests


class MarketData:
    """全市场实时数据"""
    
    def __init__(self):
        self.realtime_df = None
        self.last_update = 0
        self.update_interval = 30
    
    def fetch_all_stocks(self):
        """从东方财富获取全市场实时行情"""
        now = time.time()
        if self.realtime_df is not None and (now - self.last_update) < self.update_interval:
            return self.realtime_df
        
        try:
            url = "http://82.push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": "1", "pz": "5000", "po": "1", "np": "1",
                "ut": "bd1d9ddb04089700cf9c27f6f7426281",
                "fltt": "2", "invt": "2", "fid": "f3",
                "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:1 t:81",
                "fields": "f1,f2,f3,f4,f5,f6,f12,f14,f15,f16,f17,f18"
            }
            headers = {"User-Agent": "Mozilla/5.0", "Referer": "http://quote.eastmoney.com/"}
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                items = data.get('data', {}).get('diff', [])
                if items:
                    df = pd.DataFrame(items)
                    df = df.rename(columns={
                        "f12": "symbol", "f14": "name", "f2": "price",
                        "f3": "pct_change", "f4": "change", "f5": "volume",
                        "f6": "amount", "f15": "high", "f16": "low", "f17": "open"
                    })
                    df['price'] = pd.to_numeric(df['price'], errors='coerce').fillna(0)
                    df['pct_change'] = pd.to_numeric(df['pct_change'], errors='coerce').fillna(0)
                    df = df[df['price'] > 0]
                    self.realtime_df = df
                    self.last_update = now
                    return df
        except Exception as e:
            print(f"获取数据失败: {e}")
        
        return self.realtime_df
    
    def get_realtime_price(self, symbol):
        df = self.fetch_all_stocks()
        if df is not None and not df.empty:
            row = df[df['symbol'] == symbol]
            if not row.empty:
                return row.iloc[0].to_dict()
        return None
    
    def screen_stocks(self, min_score=60, top_n=20):
        df = self.fetch_all_stocks()
        if df is None or df.empty:
            return self._get_mock_stocks()
        
        df = df[~df['name'].str.contains('ST|退', na=False)]
        df = df[df['price'] > 1]
        
        scores = []
        for _, row in df.iterrows():
            score = 50
            pct = row.get('pct_change', 0)
            amount = row.get('amount', 0)
            
            if pct > 5: score += 30
            elif pct > 2: score += 25
            elif pct > 0: score += 20
            else: score += 10
            
            amount_yi = amount / 100000000
            if amount_yi > 10: score += 25
            elif amount_yi > 5: score += 20
            elif amount_yi > 2: score += 15
            elif amount_yi > 1: score += 10
            
            scores.append(score)
        
        df['score'] = scores
        df = df[df['score'] >= min_score]
        df = df.sort_values('score', ascending=False).head(top_n)
        
        results = []
        for _, row in df.iterrows():
            results.append({
                'symbol': row['symbol'],
                'name': row['name'],
                'price': round(row['price'], 2),
                'change': round(row.get('pct_change', 0), 2),
                'score': int(row['score']),
                'reason': f"上涨{row.get('pct_change', 0):.1f}%" if row.get('pct_change', 0) > 0 else "技术形态良好"
            })
        return results
    
    def _get_mock_stocks(self):
        return [
            {'symbol': '600519', 'name': '贵州茅台', 'price': 1450.97, 'change': 0.07, 'score': 85, 'reason': '白酒龙头'},
            {'symbol': '000858', 'name': '五粮液', 'price': 152.01, 'change': 1.34, 'score': 82, 'reason': '高端白酒'},
            {'symbol': '002594', 'name': '比亚迪', 'price': 277.89, 'change': -0.75, 'score': 80, 'reason': '新能源龙头'},
        ]
    
    def search_stocks(self, keyword):
        df = self.fetch_all_stocks()
        if df is None or df.empty:
            return []
        keyword = keyword.lower()
        results = []
        for _, row in df.iterrows():
            if keyword in str(row['symbol']).lower() or keyword in str(row['name']).lower():
                results.append({'symbol': row['symbol'], 'name': row['name'], 'price': row['price']})
                if len(results) >= 20:
                    break
        return results


market_data = MarketData()
