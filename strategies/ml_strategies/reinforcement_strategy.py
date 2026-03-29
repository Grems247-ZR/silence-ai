"""
强化学习策略 - 通过奖励机制学习最优交易
"""

import numpy as np
import pandas as pd
import random
from collections import deque
import sys
from pathlib import Path

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))
from base import BaseStrategy


class QLearningAgent:
    """Q-Learning 强化学习代理"""
    
    def __init__(self, state_size=10, action_size=3, learning_rate=0.1, discount=0.95, epsilon=1.0):
        self.state_size = state_size
        self.action_size = action_size  # 0=持有, 1=买入, 2=卖出
        self.learning_rate = learning_rate
        self.discount = discount
        self.epsilon = epsilon
        self.min_epsilon = 0.01
        self.epsilon_decay = 0.995
        
        # Q 表
        self.q_table = {}
    
    def _get_state_key(self, state):
        """将状态转换为可哈希的键"""
        return tuple(np.round(state, 2))
    
    def _extract_state(self, prices, position):
        """从价格序列提取状态"""
        if len(prices) < self.state_size:
            return None
        
        # 使用最近的价格变化作为状态
        recent_prices = prices[-self.state_size:]
        price_changes = np.diff(recent_prices) / recent_prices[:-1]
        
        # 补充特征
        features = [
            price_changes[-1] if len(price_changes) > 0 else 0,
            np.mean(price_changes) if len(price_changes) > 0 else 0,
            np.std(price_changes) if len(price_changes) > 0 else 0,
            position / 10000,  # 仓位比例
        ]
        
        return np.array(features)
    
    def get_action(self, state, training=True):
        """选择动作"""
        if state is None:
            return 0
        
        if training and np.random.rand() < self.epsilon:
            return random.randint(0, self.action_size - 1)
        
        state_key = self._get_state_key(state)
        if state_key not in self.q_table:
            return random.randint(0, self.action_size - 1)
        
        return np.argmax(self.q_table[state_key])
    
    def update_q_table(self, state, action, reward, next_state):
        """更新 Q 表"""
        if state is None or next_state is None:
            return
        
        state_key = self._get_state_key(state)
        next_state_key = self._get_state_key(next_state)
        
        if state_key not in self.q_table:
            self.q_table[state_key] = np.zeros(self.action_size)
        
        if next_state_key not in self.q_table:
            self.q_table[next_state_key] = np.zeros(self.action_size)
        
        # Q-learning 更新公式
        best_next_action = np.max(self.q_table[next_state_key])
        td_target = reward + self.discount * best_next_action
        td_error = td_target - self.q_table[state_key][action]
        self.q_table[state_key][action] += self.learning_rate * td_error
    
    def decay_epsilon(self):
        """衰减探索率"""
        self.epsilon = max(self.min_epsilon, self.epsilon * self.epsilon_decay)


class ReinforcementStrategy(BaseStrategy):
    """强化学习交易策略"""
    
    def __init__(self, name="Reinforcement", initial_balance=100000):
        super().__init__(name)
        self.agent = QLearningAgent()
        self.balance = initial_balance
        self.position = 0
        self.last_price = None
        self.training = True
        self.price_history = []
        self.last_action = 0
        self.last_state = None
        
    def _calculate_reward(self, action, old_price, new_price):
        """计算奖励"""
        reward = 0
        
        if action == 1:  # 买入
            if new_price > old_price:
                reward = (new_price - old_price) / old_price * 10
            else:
                reward = (new_price - old_price) / old_price * 5
        
        elif action == 2:  # 卖出
            if new_price < old_price:
                reward = (old_price - new_price) / old_price * 10
            else:
                reward = (old_price - new_price) / old_price * 5
        
        return reward
    
    def generate_signal(self, data):
        """生成交易信号"""
        # 获取价格
        if isinstance(data, pd.DataFrame):
            if 'close' in data.columns:
                current_price = data['close'].iloc[-1]
            else:
                current_price = data.iloc[-1, 0]
        elif isinstance(data, (list, np.ndarray)):
            current_price = data[-1]
        else:
            current_price = float(data)
        
        self.price_history.append(current_price)
        if len(self.price_history) > 100:
            self.price_history = self.price_history[-100:]
        
        if len(self.price_history) < 20:
            return self.hold()
        
        # 提取状态
        state = self.agent._extract_state(self.price_history, self.position)
        
        # 如果有上一次的状态，更新 Q 表
        if self.last_state is not None and self.last_price is not None:
            reward = self._calculate_reward(self.last_action, self.last_price, current_price)
            self.agent.update_q_table(self.last_state, self.last_action, reward, state)
            self.agent.decay_epsilon()
        
        # 获取动作
        action = self.agent.get_action(state, training=self.training)
        
        symbol = data.get('symbol', 'UNKNOWN') if hasattr(data, 'get') else 'UNKNOWN'
        
        # 保存状态用于下次更新
        self.last_state = state
        self.last_price = current_price
        self.last_action = action
        
        # 执行动作
        if action == 1:  # 买入
            return self.buy(symbol, current_price, 100)
        elif action == 2:  # 卖出
            return self.sell(symbol, current_price, 100)
        else:  # 持有
            return self.hold()
