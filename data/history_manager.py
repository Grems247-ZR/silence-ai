"""
历史数据管理器
使用 Parquet 格式缓存K线数据，大幅提升回测速度
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Tuple
import time


class HistoryManager:
    """历史数据管理器 - 本地缓存"""
    
    def __init__(self, cache_dir="data/cache/kline"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._baostock_available = self._check_baostock()
    
    def _check_baostock(self) -> bool:
        """检查 Baostock 是否可用"""
        try:
            import baostock as bs
            return True
        except ImportError:
            print("⚠ Baostock 未安装，历史数据将使用模拟数据")
            return False
    
    def _format_symbol(self, symbol: str) -> str:
        """
        格式化股票代码为 Baostock 格式
        600xxx -> sh.600xxx
        000xxx/300xxx -> sz.xxx
        """
        code = symbol.replace('.', '').strip()
        if code.startswith(('6', '9')):
            return f"sh.{code}"
        else:
            return f"sz.{code}"
    
    def _get_cache_path(self, symbol: str) -> Path:
        """获取缓存文件路径"""
        bs_symbol = self._format_symbol(symbol)
        return self.cache_dir / f"{bs_symbol}.parquet"
    
    def get_kline(self, symbol: str, start_date: str, end_date: str, 
                  refresh: bool = False) -> pd.DataFrame:
        """
        获取K线数据（优先读缓存，无则下载）
        
        Args:
            symbol: 股票代码，如 "600519"
            start_date: 开始日期，格式 "2023-01-01"
            end_date: 结束日期，格式 "2024-12-31"
            refresh: 是否强制刷新缓存
        
        Returns:
            DataFrame 包含 date, open, high, low, close, volume, amount
        """
        cache_path = self._get_cache_path(symbol)
        
        # 1. 尝试从缓存加载
        if cache_path.exists() and not refresh:
            try:
                df = pd.read_parquet(cache_path)
                df['date'] = pd.to_datetime(df['date'])
                
                # 检查缓存是否覆盖所需日期范围
                cache_min = df['date'].min().strftime('%Y-%m-%d')
                cache_max = df['date'].max().strftime('%Y-%m-%d')
                
                if cache_min <= start_date and cache_max >= end_date:
                    # 筛选日期范围
                    mask = (df['date'] >= start_date) & (df['date'] <= end_date)
                    result = df[mask].copy()
                    if len(result) > 0:
                        return result
            except Exception as e:
                print(f"读取缓存失败: {e}")
        
        # 2. 缓存不存在或需刷新，从网络下载
        return self._download_from_baostock(symbol, start_date, end_date, cache_path)
    
    def _download_from_baostock(self, symbol: str, start_date: str, 
                                 end_date: str, cache_path: Path) -> pd.DataFrame:
        """从 Baostock 下载数据并缓存"""
        if not self._baostock_available:
            return self._generate_mock_data(symbol, start_date, end_date)
        
        try:
            import baostock as bs
            
            bs_symbol = self._format_symbol(symbol)
            
            # 登录
            lg = bs.login()
            if lg.error_code != "0":
                print(f"Baostock 登录失败: {lg.error_msg}")
                return self._generate_mock_data(symbol, start_date, end_date)
            
            # 查询历史数据
            rs = bs.query_history_k_data_plus(
                bs_symbol,
                "date,open,high,low,close,volume,amount,pctChg",
                start_date=start_date,
                end_date=end_date,
                frequency="d",
                adjustflag="2"  # 2=前复权，适合回测
            )
            
            # 收集数据
            data_list = []
            while (rs.error_code == '0') and rs.next():
                data_list.append(rs.get_row_data())
            
            bs.logout()
            
            if not data_list:
                print(f"⚠ 未获取到 {symbol} 的数据")
                return self._generate_mock_data(symbol, start_date, end_date)
            
            # 创建 DataFrame
            df = pd.DataFrame(data_list, columns=rs.fields)
            
            # 类型转换
            numeric_cols = ['open', 'high', 'low', 'close', 'volume', 'amount', 'pctChg']
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
            # 日期转换
            df['date'] = pd.to_datetime(df['date'])
            
            # 排序
            df = df.sort_values('date').reset_index(drop=True)
            
            # 保存到缓存
            try:
                df.to_parquet(cache_path, index=False)
                print(f"✅ 已缓存 {symbol} 历史数据: {len(df)} 条")
            except Exception as e:
                print(f"保存缓存失败: {e}")
            
            return df
            
        except Exception as e:
            print(f"下载 {symbol} 历史数据失败: {e}")
            return self._generate_mock_data(symbol, start_date, end_date)
    
    def _generate_mock_data(self, symbol: str, start_date: str, 
                            end_date: str) -> pd.DataFrame:
        """生成模拟数据（降级方案）"""
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        
        # 生成日期序列
        dates = []
        current = start
        while current <= end:
            dates.append(current)
            current += timedelta(days=1)
        
        if len(dates) == 0:
            return pd.DataFrame()
        
        # 根据代码生成基础价格
        code_num = int(symbol[-4:]) if symbol[-4:].isdigit() else 0
        base_price = 30 + (code_num % 70)
        
        # 生成价格序列
        prices = [base_price]
        for i in range(1, len(dates)):
            change = np.random.randn() * 0.02
            prices.append(max(1, prices[-1] * (1 + change)))
        
        # 构建 DataFrame
        data = []
        for i, (d, c) in enumerate(zip(dates, prices)):
            amplitude = c * 0.02
            data.append({
                'date': d,
                'open': round(c * (1 + np.random.randn() * 0.01), 2),
                'high': round(c + amplitude, 2),
                'low': round(c - amplitude, 2),
                'close': round(c, 2),
                'volume': int(np.random.uniform(1e6, 5e7)),
                'amount': round(c * np.random.uniform(1e6, 5e7), 2),
                'pctChg': round(np.random.randn() * 2, 2)
            })
        
        return pd.DataFrame(data)
    
    def update_daily(self, symbol: str) -> bool:
        """
        更新单只股票到最新交易日
        
        Returns:
            bool: 是否更新成功
        """
        today = datetime.now().strftime('%Y-%m-%d')
        cache_path = self._get_cache_path(symbol)
        
        # 获取现有数据
        if cache_path.exists():
            try:
                df = pd.read_parquet(cache_path)
                last_date = df['date'].max()
                start_date = (last_date + timedelta(days=1)).strftime('%Y-%m-%d')
                
                if start_date > today:
                    return True  # 已是最新
            except:
                start_date = "2020-01-01"
        else:
            start_date = "2020-01-01"
        
        # 下载新数据
        new_data = self._download_from_baostock(symbol, start_date, today, cache_path)
        
        return len(new_data) > 0
    
    def refresh_all(self, watchlist: list) -> dict:
        """
        批量刷新股票池
        
        Args:
            watchlist: 股票代码列表
        
        Returns:
            刷新结果统计
        """
        results = {'success': [], 'failed': []}
        
        for symbol in watchlist:
            print(f"🔄 正在同步 {symbol}...")
            if self.update_daily(symbol):
                results['success'].append(symbol)
            else:
                results['failed'].append(symbol)
            time.sleep(0.5)  # 避免请求过快
        
        return results
    
    def get_cache_info(self, symbol: str) -> Optional[dict]:
        """获取缓存信息"""
        cache_path = self._get_cache_path(symbol)
        if not cache_path.exists():
            return None
        
        try:
            df = pd.read_parquet(cache_path)
            return {
                'symbol': symbol,
                'records': len(df),
                'first_date': df['date'].min().strftime('%Y-%m-%d'),
                'last_date': df['date'].max().strftime('%Y-%m-%d'),
                'file_size': f"{cache_path.stat().st_size / 1024:.1f} KB"
            }
        except:
            return None


# 全局实例
history_manager = HistoryManager()


# 测试代码
if __name__ == "__main__":
    print("测试历史数据管理器...")
    
    # 测试获取数据
    df = history_manager.get_kline("600519", "2024-01-01", "2024-12-31")
    if not df.empty:
        print(f"✅ 获取到 {len(df)} 条数据")
        print(df.head())
    
    # 查看缓存信息
    info = history_manager.get_cache_info("600519")
    if info:
        print(f"\n📊 缓存信息: {info}")
