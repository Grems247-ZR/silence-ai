"""
LSTM 深度学习预测策略
"""

import numpy as np
import pandas as pd
import warnings
import sys
from pathlib import Path

warnings.filterwarnings('ignore')

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))
from base import BaseStrategy

# 尝试导入 TensorFlow
try:
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM, Dense, Dropout
    from tensorflow.keras.optimizers import Adam
    from sklearn.preprocessing import MinMaxScaler
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    print("⚠ TensorFlow 未安装，LSTM策略将使用简化版本")


class LSTMStrategy(BaseStrategy):
    """LSTM 深度学习预测策略"""
    
    def __init__(self, name="LSTM", lookback=30, epochs=10):
        super().__init__(name)
        self.lookback = lookback
        self.epochs = epochs
        self.model = None
        self.scaler = MinMaxScaler() if TENSORFLOW_AVAILABLE else None
        self.trained = False
        self.price_history = []
        
        if TENSORFLOW_AVAILABLE:
            self._init_model()
    
    def _init_model(self):
        """初始化 LSTM 模型"""
        if not TENSORFLOW_AVAILABLE:
            return
        
        self.model = Sequential([
            LSTM(50, return_sequences=True, input_shape=(self.lookback, 1)),
            Dropout(0.2),
            LSTM(50, return_sequences=False),
            Dropout(0.2),
            Dense(25),
            Dense(1)
        ])
        self.model.compile(optimizer=Adam(learning_rate=0.001), loss='mse')
    
    def _prepare_data(self, data):
        """准备训练数据"""
        if len(data) < self.lookback + 1:
            return None, None
        
        X, y = [], []
        for i in range(self.lookback, len(data)):
            X.append(data[i-self.lookback:i])
            y.append(data[i])
        
        return np.array(X), np.array(y)
    
    def train(self, price_data):
        """训练模型"""
        if not TENSORFLOW_AVAILABLE or len(price_data) < self.lookback + 10:
            return False
        
        try:
            prices = np.array(price_data).reshape(-1, 1)
            scaled_prices = self.scaler.fit_transform(prices)
            
            X, y = self._prepare_data(scaled_prices.flatten())
            if X is None:
                return False
            
            X = X.reshape((X.shape[0], X.shape[1], 1))
            self.model.fit(X, y, epochs=self.epochs, batch_size=32, verbose=0)
            self.trained = True
            return True
        except Exception as e:
            print(f"LSTM 训练失败: {e}")
            return False
    
    def predict(self, recent_prices):
        """预测下一价格"""
        if not self.trained or not TENSORFLOW_AVAILABLE:
            return None
        
        try:
            prices = np.array(recent_prices[-self.lookback:]).reshape(-1, 1)
            scaled = self.scaler.transform(prices)
            X = scaled.reshape((1, self.lookback, 1))
            pred_scaled = self.model.predict(X, verbose=0)
            pred_price = self.scaler.inverse_transform(pred_scaled)[0, 0]
            return pred_price
        except Exception as e:
            return None
    
    def generate_signal(self, data):
        """生成交易信号"""
        # 获取价格数据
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
        
        if len(self.price_history) >= self.lookback + 50 and not self.trained:
            self.train(self.price_history)
        
        if len(self.price_history) >= self.lookback:
            pred_price = self.predict(self.price_history)
            current_price = prices[-1]
            
            if pred_price:
                predicted_change = (pred_price - current_price) / current_price * 100
                symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
                
                if predicted_change > 2:
                    return self.buy(symbol, current_price, 100)
                elif predicted_change < -2:
                    return self.sell(symbol, current_price, 100)
        
        return self.hold()
