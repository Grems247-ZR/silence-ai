"""
数据源配置
"""

# 数据源配置
DATA_SOURCES = {
    'akshare': {
        'enabled': True,
        'priority': 1,
        'rate_limit': 2,  # 每秒请求数
        'timeout': 10,
        'retry': 3
    },
    'sina': {
        'enabled': True,
        'priority': 2,
        'rate_limit': 5,
        'timeout': 5,
        'url': 'https://hq.sinajs.cn/list='
    },
    'tencent': {
        'enabled': True,
        'priority': 3,
        'rate_limit': 5,
        'timeout': 5,
        'url': 'https://web.ifzq.gtimg.cn/appstock/app/fkline/get'
    },
    'eastmoney': {
        'enabled': False,  # 暂时禁用，容易被限制
        'priority': 4,
        'rate_limit': 1,
        'timeout': 10
    }
}

# 缓存配置
CACHE_CONFIG = {
    'realtime_cache_seconds': 10,   # 实时数据缓存10秒
    'history_cache_seconds': 3600,  # 历史数据缓存1小时
    'hot_stocks_cache_seconds': 60  # 热门股缓存60秒
}

# 请求控制
REQUEST_CONFIG = {
    'min_interval': 0.5,      # 最小请求间隔（秒）
    'max_retries': 3,         # 最大重试次数
    'backoff_factor': 2       # 退避因子
}
