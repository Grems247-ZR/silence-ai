"""
机器学习策略库
包含：机器学习分类、深度学习预测、情绪分析
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')


# ============================================================
# 1. 特征工程模块
# ============================================================

class FeatureEngineer:
    """特征工程 - 为机器学习模型准备特征"""
    
    @staticmethod
    def create_features(df: pd.DataFrame) -> pd.DataFrame:
        """
        创建技术指标特征
        """
        features = df.copy()
        
        # 价格相关特征
        features['returns_1'] = features['close'].pct_change(1)
        features['returns_5'] = features['close'].pct_change(5)
        features['returns_10'] = features['close'].pct_change(10)
        features['returns_20'] = features['close'].pct_change(20)
        
        # 波动率特征
        features['volatility_5'] = features['returns_1'].rolling(5).std()
        features['volatility_10'] = features['returns_1'].rolling(10).std()
        features['volatility_20'] = features['returns_1'].rolling(20).std()
        
        # 均线特征
        features['ma5'] = features['close'].rolling(5).mean()
        features['ma10'] = features['close'].rolling(10).mean()
        features['ma20'] = features['close'].rolling(20).mean()
        features['ma60'] = features['close'].rolling(60).mean()
        
        features['ma_diff_5_10'] = features['ma5'] / features['ma10'] - 1
        features['ma_diff_10_20'] = features['ma10'] / features['ma20'] - 1
        features['ma_diff_20_60'] = features['ma20'] / features['ma60'] - 1
        
        # 价格位置
        features['price_position_20'] = (features['close'] - features['close'].rolling(20).min()) / \
                                        (features['close'].rolling(20).max() - features['close'].rolling(20).min())
        
        # 成交量特征
        features['volume_ratio'] = features['volume'] / features['volume'].rolling(20).mean()
        features['volume_change'] = features['volume'].pct_change()
        
        # RSI
        delta = features['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        features['rsi'] = 100 - (100 / (1 + rs))
        
        # MACD
        ema12 = features['close'].ewm(span=12, adjust=False).mean()
        ema26 = features['close'].ewm(span=26, adjust=False).mean()
        features['macd'] = ema12 - ema26
        features['macd_signal'] = features['macd'].ewm(span=9, adjust=False).mean()
        features['macd_hist'] = features['macd'] - features['macd_signal']
        
        # 布林带
        features['bb_middle'] = features['close'].rolling(20).mean()
        bb_std = features['close'].rolling(20).std()
        features['bb_upper'] = features['bb_middle'] + 2 * bb_std
        features['bb_lower'] = features['bb_middle'] - 2 * bb_std
        features['bb_position'] = (features['close'] - features['bb_lower']) / (features['bb_upper'] - features['bb_lower'])
        
        # 目标变量：未来5日收益率
        features['target'] = features['close'].shift(-5) / features['close'] - 1
        
        # 删除NaN
        features = features.dropna()
        
        return features


# ============================================================
# 2. 随机森林策略
# ============================================================

class RandomForestStrategy:
    """随机森林分类策略"""
    
    def __init__(self, n_estimators=100, max_depth=10, min_samples_split=5):
        self.name = "随机森林策略"
        self.model = None
        self.feature_engineer = FeatureEngineer()
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self._trained = False
        
        try:
            from sklearn.ensemble import RandomForestClassifier
            self.RandomForestClassifier = RandomForestClassifier
            self.sklearn_available = True
        except ImportError:
            print("⚠ scikit-learn 未安装")
            self.sklearn_available = False
    
    def train(self, df: pd.DataFrame):
        """训练模型"""
        if not self.sklearn_available:
            return False
        
        # 创建特征
        features_df = self.feature_engineer.create_features(df)
        
        # 准备特征和标签
        feature_cols = [c for c in features_df.columns if c not in ['target', 'date']]
        X = features_df[feature_cols].values
        y = (features_df['target'] > 0).astype(int)  # 上涨为1，下跌为0
        
        if len(X) < 100:
            print(f"数据不足，需要至少100个样本，当前{len(X)}")
            return False
        
        # 划分训练集和验证集
        split_idx = int(len(X) * 0.8)
        X_train, X_val = X[:split_idx], X[split_idx:]
        y_train, y_val = y[:split_idx], y[split_idx:]
        
        # 训练模型
        self.model = self.RandomForestClassifier(
            n_estimators=self.n_estimators,
            max_depth=self.max_depth,
            min_samples_split=self.min_samples_split,
            random_state=42,
            n_jobs=-1
        )
        self.model.fit(X_train, y_train)
        
        # 计算准确率
        train_acc = self.model.score(X_train, y_train)
        val_acc = self.model.score(X_val, y_val)
        
        print(f"✅ 随机森林训练完成 - 训练准确率: {train_acc:.2%}, 验证准确率: {val_acc:.2%}")
        
        self._trained = True
        self.feature_cols = feature_cols
        return True
    
    def predict(self, df: pd.DataFrame) -> float:
        """预测上涨概率"""
        if not self._trained or not self.sklearn_available:
            return 0.5
        
        # 创建特征
        features_df = self.feature_engineer.create_features(df)
        if len(features_df) == 0:
            return 0.5
        
        X = features_df[self.feature_cols].values[-1:]
        proba = self.model.predict_proba(X)[0]
        return proba[1]  # 上涨概率
    
    def generate_signal(self, data: pd.DataFrame) -> dict:
        """生成交易信号"""
        if not self._trained:
            return {'action': 'HOLD'}
        
        up_prob = self.predict(data)
        
        if up_prob > 0.7:
            return {'action': 'BUY', 'reason': f'随机森林预测上涨概率{up_prob:.1%}'}
        elif up_prob < 0.3:
            return {'action': 'SELL', 'reason': f'随机森林预测下跌概率{1-up_prob:.1%}'}
        
        return {'action': 'HOLD'}


# ============================================================
# 3. LSTM 深度学习策略
# ============================================================

class LSTMStrategy:
    """LSTM 深度学习预测策略"""
    
    def __init__(self, lookback=60, epochs=20, batch_size=32):
        self.name = "LSTM策略"
        self.lookback = lookback
        self.epochs = epochs
        self.batch_size = batch_size
        self.model = None
        self.scaler = None
        self._trained = False
        
        try:
            from tensorflow.keras.models import Sequential
            from tensorflow.keras.layers import LSTM, Dense, Dropout
            from tensorflow.keras.optimizers import Adam
            from sklearn.preprocessing import MinMaxScaler
            
            self.Sequential = Sequential
            self.LSTM = LSTM
            self.Dense = Dense
            self.Dropout = Dropout
            self.Adam = Adam
            self.MinMaxScaler = MinMaxScaler
            self.tf_available = True
        except ImportError:
            print("⚠ TensorFlow 未安装")
            self.tf_available = False
    
    def _build_model(self, input_shape):
        """构建LSTM模型"""
        model = self.Sequential([
            self.LSTM(50, return_sequences=True, input_shape=input_shape),
            self.Dropout(0.2),
            self.LSTM(50, return_sequences=False),
            self.Dropout(0.2),
            self.Dense(25),
            self.Dense(1)
        ])
        model.compile(optimizer=self.Adam(learning_rate=0.001), loss='mse')
        return model
    
    def _prepare_data(self, prices):
        """准备LSTM训练数据"""
        X, y = [], []
        for i in range(self.lookback, len(prices)):
            X.append(prices[i-self.lookback:i])
            y.append(prices[i])
        return np.array(X), np.array(y)
    
    def train(self, df: pd.DataFrame):
        """训练LSTM模型"""
        if not self.tf_available:
            return False
        
        close = df['close'].values
        if len(close) < self.lookback + 50:
            print(f"数据不足，需要至少{self.lookback+50}个样本")
            return False
        
        # 数据标准化
        self.scaler = self.MinMaxScaler()
        prices_scaled = self.scaler.fit_transform(close.reshape(-1, 1))
        
        # 准备数据
        X, y = self._prepare_data(prices_scaled.flatten())
        if len(X) == 0:
            return False
        
        X = X.reshape((X.shape[0], X.shape[1], 1))
        
        # 划分训练集
        split = int(len(X) * 0.8)
        X_train, X_val = X[:split], X[split:]
        y_train, y_val = y[:split], y[split:]
        
        # 构建并训练模型
        self.model = self._build_model((self.lookback, 1))
        history = self.model.fit(
            X_train, y_train,
            epochs=self.epochs,
            batch_size=self.batch_size,
            validation_data=(X_val, y_val),
            verbose=0
        )
        
        print(f"✅ LSTM训练完成 - 损失: {history.history['loss'][-1]:.4f}")
        self._trained = True
        return True
    
    def predict(self, df: pd.DataFrame) -> float:
        """预测下一价格"""
        if not self._trained or not self.tf_available:
            return None
        
        close = df['close'].values
        if len(close) < self.lookback:
            return None
        
        # 准备输入数据
        recent = close[-self.lookback:]
        recent_scaled = self.scaler.transform(recent.reshape(-1, 1))
        X = recent_scaled.reshape((1, self.lookback, 1))
        
        # 预测
        pred_scaled = self.model.predict(X, verbose=0)
        pred_price = self.scaler.inverse_transform(pred_scaled)[0, 0]
        
        return pred_price
    
    def generate_signal(self, data: pd.DataFrame) -> dict:
        """生成交易信号"""
        if not self._trained:
            return {'action': 'HOLD'}
        
        current_price = data['close'].iloc[-1]
        pred_price = self.predict(data)
        
        if pred_price:
            predicted_change = (pred_price - current_price) / current_price * 100
            
            if predicted_change > 2:
                return {'action': 'BUY', 'reason': f'LSTM预测上涨{predicted_change:.1f}%'}
            elif predicted_change < -2:
                return {'action': 'SELL', 'reason': f'LSTM预测下跌{abs(predicted_change):.1f}%'}
        
        return {'action': 'HOLD'}


# ============================================================
# 4. 情绪分析策略
# ============================================================

class SentimentStrategy:
    """情绪分析策略 - 基于新闻和市场情绪"""
    
    def __init__(self):
        self.name = "情绪分析策略"
        self.sentiment_scores = []
        
        # 情绪关键词库
        self.positive_keywords = [
            '大涨', '涨停', '突破', '利好', '业绩预增', '机构买入',
            '强烈推荐', '买入评级', '增持', '主力资金', '北向资金'
        ]
        self.negative_keywords = [
            '大跌', '跌停', '破位', '利空', '业绩下滑', '机构卖出',
            '减持', '风险提示', '资金流出', '监管', '问询'
        ]
    
    def analyze_text_sentiment(self, text: str) -> float:
        """
        分析文本情绪
        返回 -1 到 1 之间的分数
        """
        if not text:
            return 0
        
        score = 0
        text_lower = text.lower()
        
        for kw in self.positive_keywords:
            if kw in text_lower:
                score += 0.2
        
        for kw in self.negative_keywords:
            if kw in text_lower:
                score -= 0.2
        
        return max(-1, min(1, score))
    
    def analyze_price_sentiment(self, df: pd.DataFrame) -> float:
        """
        基于价格行为分析情绪
        """
        if len(df) < 20:
            return 0
        
        close = df['close'].values
        volume = df['volume'].values
        
        # 计算价格动量
        momentum = (close[-1] / close[-5] - 1) * 100
        
        # 计算成交量变化
        volume_ratio = volume[-5:].mean() / volume[-20:].mean()
        
        # 综合情绪分数
        sentiment = 0
        if momentum > 5:
            sentiment += 0.4
        elif momentum > 2:
            sentiment += 0.2
        elif momentum < -5:
            sentiment -= 0.4
        elif momentum < -2:
            sentiment -= 0.2
        
        if volume_ratio > 1.5:
            sentiment += 0.3
        elif volume_ratio > 1.2:
            sentiment += 0.1
        
        return max(-1, min(1, sentiment))
    
    def generate_signal(self, data: pd.DataFrame, news_text: str = "") -> dict:
        """生成交易信号"""
        price_sentiment = self.analyze_price_sentiment(data)
        text_sentiment = self.analyze_text_sentiment(news_text) if news_text else 0
        
        # 综合情绪
        total_sentiment = price_sentiment * 0.7 + text_sentiment * 0.3
        
        if total_sentiment > 0.5:
            return {'action': 'BUY', 'reason': f'市场情绪积极，综合分数{total_sentiment:.2f}'}
        elif total_sentiment < -0.5:
            return {'action': 'SELL', 'reason': f'市场情绪消极，综合分数{total_sentiment:.2f}'}
        
        return {'action': 'HOLD'}


# ============================================================
# 5. 集成学习策略
# ============================================================

class EnsembleStrategy:
    """集成学习策略 - 结合多个模型投票"""
    
    def __init__(self):
        self.name = "集成学习策略"
        self.strategies = []
        self.weights = []
    
    def add_strategy(self, strategy, weight=1.0):
        """添加子策略"""
        self.strategies.append(strategy)
        self.weights.append(weight)
    
    def generate_signal(self, data: pd.DataFrame) -> dict:
        """综合多个策略的信号"""
        if not self.strategies:
            return {'action': 'HOLD'}
        
        signals = {'BUY': 0, 'SELL': 0, 'HOLD': 0}
        
        for strategy, weight in zip(self.strategies, self.weights):
            try:
                signal = strategy.generate_signal(data)
                signals[signal['action']] += weight
            except:
                pass
        
        # 投票决定
        if signals['BUY'] > signals['SELL']:
            return {'action': 'BUY', 'reason': f'集成投票: 买入{signals["BUY"]} vs 卖出{signals["SELL"]}'}
        elif signals['SELL'] > signals['BUY']:
            return {'action': 'SELL', 'reason': f'集成投票: 卖出{signals["SELL"]} vs 买入{signals["BUY"]}'}
        
        return {'action': 'HOLD'}


# 策略注册表
ML_STRATEGIES = {
    'RF': RandomForestStrategy,
    'LSTM': LSTMStrategy,
    'SENTIMENT': SentimentStrategy,
    'ENSEMBLE': EnsembleStrategy
}


def get_ml_strategy(name: str, **params):
    """获取机器学习策略实例"""
    if name in ML_STRATEGIES:
        return ML_STRATEGIES[name](**params)
    return None
