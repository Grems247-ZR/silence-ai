"""
股票智能分析模块
基于财务数据、技术指标、行业前景进行综合评分
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
from pathlib import Path


class StockAnalyzer:
    """股票智能分析器"""
    
    def __init__(self):
        self.cache_file = Path("data/stock_analysis.json")
        self.analysis_cache = {}
        self._load_cache()
    
    def _load_cache(self):
        """加载缓存"""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self.analysis_cache = json.load(f)
            except:
                pass
    
    def _save_cache(self):
        """保存缓存"""
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(self.analysis_cache, f, ensure_ascii=False, indent=2)
    
    def analyze_stock(self, symbol, historical_data=None, fundamentals=None):
        """综合分析单只股票"""
        # 检查缓存
        if symbol in self.analysis_cache:
            cache_time = self.analysis_cache[symbol].get('time', 0)
            if datetime.now().timestamp() - cache_time < 86400:  # 24小时缓存
                return self.analysis_cache[symbol]
        
        analysis = {
            'symbol': symbol,
            'name': self._get_stock_name(symbol),
            'time': datetime.now().timestamp(),
            'scores': {},
            'total_score': 0,
            'rating': '',
            'recommendation': '',
            'details': {}
        }
        
        # 1. 技术面分析
        if historical_data is not None:
            tech_score = self._analyze_technical(historical_data)
            analysis['scores']['technical'] = tech_score
            analysis['details']['technical'] = self._get_technical_details(historical_data)
        
        # 2. 基本面分析
        if fundamentals:
            fund_score = self._analyze_fundamental(fundamentals)
            analysis['scores']['fundamental'] = fund_score
            analysis['details']['fundamental'] = fundamentals
        
        # 3. 行业前景分析
        industry_score = self._analyze_industry(symbol)
        analysis['scores']['industry'] = industry_score
        
        # 4. 市场情绪分析
        sentiment_score = self._analyze_sentiment(symbol)
        analysis['scores']['sentiment'] = sentiment_score
        
        # 计算总分
        weights = {'technical': 0.3, 'fundamental': 0.4, 'industry': 0.2, 'sentiment': 0.1}
        total_score = sum(analysis['scores'].get(k, 50) * weights[k] for k in weights if k in analysis['scores'])
        analysis['total_score'] = round(total_score, 2)
        
        # 评级
        if total_score >= 85:
            analysis['rating'] = '⭐⭐⭐⭐⭐ 强烈推荐'
            analysis['recommendation'] = '优质标的，基本面优秀，技术面强势，建议积极配置'
        elif total_score >= 75:
            analysis['rating'] = '⭐⭐⭐⭐ 推荐'
            analysis['recommendation'] = '表现良好，具有成长潜力，建议关注'
        elif total_score >= 65:
            analysis['rating'] = '⭐⭐⭐ 中性'
            analysis['recommendation'] = '表现平稳，可适当配置，等待更好时机'
        elif total_score >= 55:
            analysis['rating'] = '⭐⭐ 谨慎'
            analysis['recommendation'] = '存在不确定性，建议观望'
        else:
            analysis['rating'] = '⭐ 回避'
            analysis['recommendation'] = '风险较高，不建议介入'
        
        # 缓存结果
        self.analysis_cache[symbol] = analysis
        self._save_cache()
        
        return analysis
    
    def _analyze_technical(self, data):
        """技术面分析"""
        if len(data) < 60:
            return 50
        
        try:
            close = data['收盘'].values if '收盘' in data else data['close'].values
            score = 50
            
            # 计算均线
            ma5 = np.mean(close[-5:])
            ma20 = np.mean(close[-20:])
            ma60 = np.mean(close[-60:])
            
            # 均线多头排列
            if ma5 > ma20 > ma60:
                score += 15
            elif ma5 < ma20 < ma60:
                score -= 15
            
            # RSI
            deltas = np.diff(close)
            gains = deltas[deltas > 0].sum()
            losses = -deltas[deltas < 0].sum()
            if losses > 0:
                rs = gains / losses
                rsi = 100 - 100 / (1 + rs)
                
                if rsi < 30:
                    score += 10  # 超卖
                elif rsi > 70:
                    score -= 10  # 超买
            
            # 成交量
            if '成交量' in data:
                volume = data['成交量'].values[-10:]
                avg_volume = np.mean(volume)
                if volume[-1] > avg_volume * 1.5:
                    score += 10
                elif volume[-1] < avg_volume * 0.5:
                    score -= 5
            
            return min(max(score, 0), 100)
        except:
            return 50
    
    def _analyze_fundamental(self, fundamentals):
        """基本面分析"""
        score = 60
        
        # PE 估值
        pe = fundamentals.get('pe', 20)
        if pe < 15:
            score += 10
        elif pe > 40:
            score -= 10
        
        # ROE
        roe = fundamentals.get('roe', 10)
        if roe > 20:
            score += 15
        elif roe > 15:
            score += 5
        elif roe < 5:
            score -= 10
        
        # 营收增长率
        revenue_growth = fundamentals.get('revenue_growth', 10)
        if revenue_growth > 30:
            score += 15
        elif revenue_growth > 15:
            score += 5
        elif revenue_growth < 0:
            score -= 10
        
        # 净利润增长率
        profit_growth = fundamentals.get('profit_growth', 10)
        if profit_growth > 30:
            score += 15
        elif profit_growth > 15:
            score += 5
        elif profit_growth < 0:
            score -= 10
        
        return min(max(score, 0), 100)
    
    def _analyze_industry(self, symbol):
        """行业前景分析"""
        # 行业分类
        industries = {
            '白酒': ['600519', '000858', '000568', '002304', '600809'],
            '新能源': ['002594', '300750', '601012', '300274', '002459'],
            '科技': ['000333', '000651', '600690', '002415', '000725'],
            '金融': ['600036', '601318', '000001', '600016', '601398'],
            '医药': ['600276', '000538', '300760', '002007', '600196'],
            '消费': ['601888', '600887', '603288', '002027', '300015']
        }
        
        industry_scores = {
            '白酒': 85,      # 高端消费，盈利能力强劲
            '新能源': 90,    # 政策支持，高速增长
            '科技': 80,      # 国产替代，技术创新
            '金融': 70,      # 估值较低，稳定分红
            '医药': 85,      # 人口老龄化，刚需
            '消费': 80       # 消费升级，韧性
        }
        
        for industry, codes in industries.items():
            if symbol in codes:
                return industry_scores.get(industry, 65)
        
        return 65
    
    def _analyze_sentiment(self, symbol):
        """市场情绪分析"""
        # 简化的情绪分析
        hot_stocks = ['600519', '002594', '300750', '000858', '000333']
        if symbol in hot_stocks:
            return 80
        
        return 60
    
    def _get_technical_details(self, data):
        """获取技术指标详情"""
        if len(data) < 20:
            return {}
        
        close = data['收盘'].values if '收盘' in data else data['close'].values
        
        # 计算指标
        ma5 = np.mean(close[-5:])
        ma20 = np.mean(close[-20:])
        
        # 趋势判断
        if ma5 > ma20:
            trend = "上升趋势"
        else:
            trend = "下降趋势"
        
        return {
            'trend': trend,
            'ma5': round(ma5, 2),
            'ma20': round(ma20, 2),
            'current_price': round(close[-1], 2),
            'volatility': round(np.std(close[-20:]) / np.mean(close[-20:]) * 100, 2)
        }
    
    def _get_stock_name(self, symbol):
        """获取股票名称"""
        stock_names = {
            '600519': '贵州茅台', '000858': '五粮液', '002594': '比亚迪',
            '300750': '宁德时代', '000333': '美的集团', '600036': '招商银行',
            '601318': '中国平安', '600276': '恒瑞医药', '000568': '泸州老窖',
            '601012': '隆基绿能', '300274': '阳光电源', '002415': '海康威视',
            '000725': '京东方A', '600690': '海尔智家', '000651': '格力电器',
            '600887': '伊利股份', '603288': '海天味业', '601888': '中国中免'
        }
        return stock_names.get(symbol, f'股票{symbol}')
    
    def get_top_recommendations(self, limit=10):
        """获取推荐股票列表"""
        # 预设的优质股票池
        candidates = [
            {'symbol': '600519', 'name': '贵州茅台', 'industry': '白酒', 'reason': '白酒龙头，品牌价值高，盈利能力强劲'},
            {'symbol': '000858', 'name': '五粮液', 'industry': '白酒', 'reason': '高端白酒第二品牌，增长稳定'},
            {'symbol': '002594', 'name': '比亚迪', 'industry': '新能源', 'reason': '新能源汽车龙头，技术领先，全球布局'},
            {'symbol': '300750', 'name': '宁德时代', 'industry': '新能源', 'reason': '动力电池全球第一，技术壁垒高'},
            {'symbol': '000333', 'name': '美的集团', 'industry': '家电', 'reason': '家电龙头，多元化发展，海外市场广阔'},
            {'symbol': '600036', 'name': '招商银行', 'industry': '金融', 'reason': '零售银行标杆，资产质量优异'},
            {'symbol': '600276', 'name': '恒瑞医药', 'industry': '医药', 'reason': '创新药龙头，研发投入大'},
            {'symbol': '000568', 'name': '泸州老窖', 'industry': '白酒', 'reason': '高端白酒，品牌底蕴深厚'},
            {'symbol': '601012', 'name': '隆基绿能', 'industry': '新能源', 'reason': '光伏龙头，技术领先'},
            {'symbol': '300274', 'name': '阳光电源', 'industry': '新能源', 'reason': '逆变器龙头，储能业务快速增长'},
            {'symbol': '002415', 'name': '海康威视', 'industry': '科技', 'reason': '安防龙头，AI赋能，全球领先'},
            {'symbol': '600690', 'name': '海尔智家', 'industry': '家电', 'reason': '高端家电，全球化布局'},
            {'symbol': '000651', 'name': '格力电器', 'industry': '家电', 'reason': '空调龙头，高分红'},
            {'symbol': '600887', 'name': '伊利股份', 'industry': '消费', 'reason': '乳业龙头，市场份额领先'},
            {'symbol': '603288', 'name': '海天味业', 'industry': '消费', 'reason': '调味品龙头，刚需消费'},
            {'symbol': '601888', 'name': '中国中免', 'industry': '消费', 'reason': '免税龙头，政策红利'}
        ]
        
        # 为每个股票添加评分
        recommendations = []
        for stock in candidates:
            # 简单评分（可根据行业和理由打分）
            base_score = 70
            if '龙头' in stock['reason']:
                base_score += 10
            if '全球' in stock['reason']:
                base_score += 5
            if '技术领先' in stock['reason']:
                base_score += 10
            if '高分红' in stock['reason']:
                base_score += 5
            
            # 行业加分
            if stock['industry'] == '新能源':
                base_score += 10
            elif stock['industry'] == '白酒':
                base_score += 8
            elif stock['industry'] == '医药':
                base_score += 8
            
            stock['score'] = min(base_score, 98)
            stock['rating'] = self._get_rating(stock['score'])
            recommendations.append(stock)
        
        # 按评分排序
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return recommendations[:limit]
    
    def _get_rating(self, score):
        """根据分数获取评级"""
        if score >= 85:
            return '强烈推荐'
        elif score >= 75:
            return '推荐'
        elif score >= 65:
            return '中性'
        elif score >= 55:
            return '谨慎'
        else:
            return '回避'


# 创建全局实例
stock_analyzer = StockAnalyzer()
