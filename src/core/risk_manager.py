"""
风控管理模块
"""

from datetime import datetime


class RiskManager:
    """风险管理器"""
    
    def __init__(self):
        self.daily_pnl = 0
        self.today = datetime.now().date()
        self.orders_today = 0
        self.max_position = 100000
        self.max_daily_loss = 5000
    
    def check_order(self, order, account):
        """
        检查订单是否符合风控规则
        """
        # 1. 检查每日亏损限制
        if account.get('pnl', 0) < -self.max_daily_loss:
            return False, f"今日亏损已达上限: {abs(account['pnl'])}"
        
        # 2. 检查最大持仓限制
        if order['action'] == 'BUY':
            estimated_cost = order['quantity'] * (order.get('price') or 100)
            if estimated_cost > self.max_position:
                return False, f"单笔交易金额超限: {estimated_cost}"
        
        # 3. 检查资金是否充足
        if order['action'] == 'BUY':
            estimated_cost = order['quantity'] * (order.get('price') or 100)
            if estimated_cost > account.get('cash', 0):
                return False, f"资金不足: 需要 {estimated_cost}, 可用 {account.get('cash', 0)}"
        
        # 4. 检查卖空限制
        if order['action'] == 'SELL':
            position = account.get('positions', {}).get(order['symbol'], 0)
            if order['quantity'] > position:
                return False, f"持仓不足: 需要 {order['quantity']}, 持有 {position}"
        
        return True, "通过"
    
    def update_daily(self):
        """每日重置"""
        today = datetime.now().date()
        if today != self.today:
            self.daily_pnl = 0
            self.orders_today = 0
            self.today = today
    
    def record_trade(self, trade):
        """记录交易"""
        self.orders_today += 1
        if trade.get('type') == 'BUY':
            self.daily_pnl -= trade.get('cost', 0)
        else:
            self.daily_pnl += trade.get('proceed', 0)


risk_manager = RiskManager()
