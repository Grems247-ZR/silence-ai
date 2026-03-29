#!/usr/bin/env python
"""
数据源初始化脚本 - 只需运行一次
获取股票名称列表并预热热门股票K线
"""

import sys
import time
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from data.data_source_manager import dsm

print("=" * 60)
print("🔧 Silence AI 数据源初始化")
print("=" * 60)

# 1. 获取股票名称列表
print("\n📊 步骤1: 获取全市场股票名称列表...")
try:
    stocks = dsm.get_all_stocks()
    print(f"✅ 成功加载 {len(stocks)} 只股票")
except Exception as e:
    print(f"❌ 失败: {e}")

# 2. 预热热门股票K线
print("\n📈 步骤2: 预热热门股票K线数据...")
hot_codes = ['600519', '000858', '002594', '300750', '000333', '600036', '601318', '600276', '601012', '002415']

for i, code in enumerate(hot_codes):
    name = dsm.get_stock_name(code)
    print(f"   ({i+1}/{len(hot_codes)}) {code} {name}...", end=" ")
    try:
        kline = dsm.get_kline(code, "d", 100)
        print(f"✅ {len(kline)} 条")
    except Exception as e:
        print(f"⚠️ 失败: {e}")
    time.sleep(0.5)

print("\n" + "=" * 60)
print("✅ 初始化完成！")
print("=" * 60)
