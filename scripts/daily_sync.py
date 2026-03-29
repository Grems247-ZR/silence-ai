#!/usr/bin/env python
"""
每日收盘后自动同步脚本
建议使用 crontab 定时执行
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from data.history_manager import history_manager


def daily_sync_task(watchlist=None):
    """
    每日收盘后更新所有自选股或核心池的历史数据
    """
    if watchlist is None:
        # 默认核心股票池
        watchlist = [
            "600519", "000858", "002594", "300750", "000333",
            "600036", "601318", "600276", "000568", "601012",
            "002415", "600690", "000651", "600887", "603288"
        ]
    
    print("=" * 60)
    print("📊 开始每日历史数据同步")
    print("=" * 60)
    
    results = history_manager.refresh_all(watchlist)
    
    print("\n" + "=" * 60)
    print(f"✅ 同步完成")
    print(f"   成功: {len(results['success'])} 只")
    print(f"   失败: {len(results['failed'])} 只")
    if results['failed']:
        print(f"   失败列表: {results['failed']}")
    print("=" * 60)


if __name__ == "__main__":
    daily_sync_task()
