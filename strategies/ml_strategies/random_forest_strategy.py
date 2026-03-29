"""
随机森林分类策略 - 预测涨跌方向
"""

import numpy as np
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from base import BaseStrategy

try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("⚠ scikit-learn 未安装")


class RandomForestStrategy(BaseStrategy):
    """随机森林分类策略"""
    
    def __init__(self, name="RandomForest", n_estimators=100, max_depth=10):
        super().__init__(name)
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.model = None
        self.scaler = StandardScaler() if SKLEARN_AVAILABLE else None
        self.trained = False
        self.price_history = []
    
    def _extract_features(self, prices):
        """提取技术指标作为特征"""
        if len(prices) < 20:
            return None
        
        features = []
        
        # 1. 收益率
        returns = np.diff(prices) / prices[:-1]
        features.append(np.mean(returns[-5:]) if len(returns) >= 5 else 0)
        features.append(np.std(returns[-5:]) if len(returns) >= 5 else 0)
        
        # 2. 移动平均线
        ma5 = np.mean(prices[-5:])
        ma10 = np.mean(prices[-10:]) if len(prices) >= 10 else ma5
        ma20 = np.mean(prices[-20:]) if len(prices) >= 20 else ma5
        features.append(ma5 / ma10 - 1 if ma10 > 0 else 0)
        features.append(ma5 / ma20 - 1 if ma20 > 0 else 0)
        
        # 3. 价格位置
        high = np.max(prices[-20:])
        low = np.min(prices[-20:])
        features.append((prices[-1] - low) / (high - low) if high > low else 0.5)
        
        # 4. 波动率
        features.append(np.std(returns[-20:]) if len(returns) >= 20 else 0)
        
        return np.array(features)
    
    def train(self, price_series):
        """训练模型"""
        if not SKLEARN_AVAILABLE:
            return False
        
        try:
            X = []
            y = []
            
            for i in range(50, len(price_series) - 6):
                features = self._extract_features(price_series[:i+1])
                if features is not None:
                    X.append(features)
                    future_return = (price_series[i+5] - price_series[i]) / price_series[i]
                    y.append(1 if future_return > 0.02 else 0)
            
            if len(X) < 50:
                return False
            
            X = np.array(X)
            y = np.array(y)
            
            X_scaled = self.scaler.fit_transform(X)
            
            self.model = RandomForestClassifier(
                n_estimators=self.n_estimators,
                max_depth=self.max_depth,
                random_state=42
            )
            self.model.fit(X_scaled, y)
            self.trained = True
            return True
            
        except Exception as e:
            print(f"随机森林训练失败: {e}")
            return False
    
    def predict(self, prices):
        """预测涨跌"""
        if not self.trained or not SKLEARN_AVAILABLE:
            return 0.5
        
        try:
            features = self._extract_features(prices)
            if features is None:
                return 0.5
            
            features_scaled = self.scaler.transform(features.reshape(1, -1))
            proba = self.model.predict_proba(features_scaled)[0]
            return proba[1] if len(proba) > 1 else 0.5
        except Exception as e:
            return 0.5
    
    def generate_signal(self, data):
        """生成交易信号"""
        if isinstance(data, pd.DataFrame):
            if 'close' in data.columns:
                prices = data['close'].values
            else:
                prices = data.iloc[:, 0].values
        else:
            prices = np.array(data)
        
        self.price_history.extend(prices.tolist())
        if len(self.price_history) > 500:
            self.price_history = self.price_history[-500:]
        
        if len(self.price_history) >= 100 and not self.trained:
            self.train(self.price_history)
        
        if len(self.price_history) >= 50:
            up_prob = self.predict(self.price_history)
            current_price = prices[-1]
            symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
            
            if up_prob > 0.7:
                return self.buy(symbol, current_price, 100)
            elif up_prob < 0.3:
                return self.sell(symbol, current_price, 100)
        
        return self.hold()
