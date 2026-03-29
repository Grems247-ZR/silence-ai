"""
历史数据模块
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random


class HistoricalData:
    def get_daily_data(self, symbol, start_date, end_date):
        start = datetime.strptime(start_date, '%Y%m%d')
        end = datetime.strptime(end_date, '%Y%m%d')
        dates = []
        current = start
        while current <= end:
            dates.append(current)
            current += timedelta(days=1)
        
        if len(dates) == 0:
            return pd.DataFrame()
        
        code_num = int(symbol[-4:]) if symbol[-4:].isdigit() else 0
        base = 30 + (code_num % 70)
        prices = [base]
        for i in range(1, len(dates)):
            change = np.random.randn() * 0.02
            prices.append(max(1, prices[-1] * (1 + change)))
        
        data = []
        for i, (d, c) in enumerate(zip(dates, prices)):
            amplitude = c * random.uniform(0.01, 0.03)
            o = c * (1 + random.uniform(-0.02, 0.02))
            h = max(o, c) + amplitude
            l = min(o, c) - amplitude
            v = int(random.uniform(1e6, 5e7))
            data.append({
                'date': d.strftime('%Y-%m-%d'),
                'open': round(o, 2),
                'close': round(c, 2),
                'high': round(h, 2),
                'low': round(l, 2),
                'volume': v
            })
        return pd.DataFrame(data)


data_historical = HistoricalData()
