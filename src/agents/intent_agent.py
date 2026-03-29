import re


class IntentAgent:
    """解析用户的自然语言交易意图"""
    
    def __init__(self):
        # 定义关键词库
        self.keywords = {
            "buy": ["买入", "买", "做多", "看涨", "购买", "建仓"],
            "sell": ["卖出", "卖", "做空", "看跌", "平仓"],
            "condition": {
                "above": ["涨到", "超过", "高于", "突破", "大于", "上涨到"],
                "below": ["跌破", "低于", "小于", "下跌到", "降到"],
                "equals": ["等于", "达到"]
            },
            "quantity": ["股", "手", "份", "张"],
            "price": ["元", "块", "美金", "美元"]
        }
        
        # 股票代码映射
        self.stock_map = {
            "茅台": "600519",
            "贵州茅台": "600519",
            "宁德时代": "300750",
            "比亚迪": "002594",
            "腾讯": "00700",
            "腾讯控股": "00700",
            "阿里巴巴": "09988",
            "阿里": "09988"
        }
    
    def parse_sync(self, user_input):
        """
        解析用户输入的自然语言指令
        """
        result = {
            "success": True,
            "action": None,
            "symbol": None,
            "symbol_name": None,
            "condition": None,
            "condition_value": None,
            "quantity": None,
            "price_type": "market",
            "limit_price": None,
            "raw_input": user_input,
            "message": ""
        }
        
        # 1. 识别买卖方向
        result["action"] = self._identify_action(user_input)
        
        # 2. 识别股票
        symbol_info = self._identify_symbol(user_input)
        result["symbol_name"] = symbol_info["name"]
        result["symbol"] = symbol_info["code"]
        
        # 3. 识别条件
        condition_info = self._identify_condition(user_input)
        result["condition"] = condition_info["type"]
        result["condition_value"] = condition_info["value"]
        
        # 4. 识别数量
        result["quantity"] = self._identify_quantity(user_input)
        
        # 5. 识别价格类型
        price_info = self._identify_price(user_input)
        result["price_type"] = price_info["type"]
        result["limit_price"] = price_info["value"]
        
        # 6. 验证
        validation = self._validate(result)
        result["success"] = validation["valid"]
        result["message"] = validation["message"]
        
        return result
    
    def _identify_action(self, text):
        """识别买卖方向"""
        for word in self.keywords["buy"]:
            if word in text:
                return "BUY"
        for word in self.keywords["sell"]:
            if word in text:
                return "SELL"
        return None
    
    def _identify_symbol(self, text):
        """识别股票代码或名称"""
        result = {"name": None, "code": None}
        
        # 先匹配股票代码（6位数字）
        code_match = re.search(r'\b(\d{6})\b', text)
        if code_match:
            result["code"] = code_match.group(1)
            return result
        
        # 匹配股票名称：从股票映射中查找
        for stock_name, stock_code in self.stock_map.items():
            if stock_name in text:
                result["name"] = stock_name
                result["code"] = stock_code
                return result
        
        # 匹配中文名称（2-4个汉字）
        name_match = re.search(r'[\u4e00-\u9fa5]{2,4}', text)
        if name_match:
            name = name_match.group()
            result["name"] = name
            # 如果不在映射中，尝试查找部分匹配
            for stock_name, stock_code in self.stock_map.items():
                if name in stock_name or stock_name in name:
                    result["code"] = stock_code
                    break
        
        return result
    
    def _identify_condition(self, text):
        """识别条件单的触发条件"""
        result = {"type": None, "value": None}
        
        # 提取所有数字
        numbers = re.findall(r'(\d+(?:\.\d+)?)', text)
        
        # 检查各种条件关键词
        for cond_type, keywords in self.keywords["condition"].items():
            for keyword in keywords:
                if keyword in text:
                    result["type"] = cond_type
                    # 找到关键词后面的数字
                    pattern = keyword + r'\s*(\d+(?:\.\d+)?)'
                    match = re.search(pattern, text)
                    if match:
                        result["value"] = float(match.group(1))
                    elif numbers:
                        result["value"] = float(numbers[0])
                    return result
        
        return result
    
    def _identify_quantity(self, text):
        """识别交易数量"""
        # 匹配数字 + 单位
        for unit in self.keywords["quantity"]:
            pattern = r'(\d+)\s*' + unit
            match = re.search(pattern, text)
            if match:
                return int(match.group(1))
        
        # 如果没有找到单位，取最后一个数字
        numbers = re.findall(r'(\d+)', text)
        if numbers:
            return int(numbers[-1])
        
        return None
    
    def _identify_price(self, text):
        """识别价格类型"""
        result = {"type": "market", "value": None}
        
        if "限价" in text or "限价单" in text:
            result["type"] = "limit"
            numbers = re.findall(r'(\d+(?:\.\d+)?)', text)
            if numbers:
                result["value"] = float(numbers[-1])
        
        return result
    
    def _validate(self, result):
        """验证解析结果"""
        errors = []
        
        if not result["action"]:
            errors.append("未识别到买卖方向（买入/卖出）")
        
        if not result["symbol"] and not result["symbol_name"]:
            errors.append("未识别到股票代码或名称")
        
        if result["condition"] and result["condition_value"] is None:
            errors.append("设置了条件单但未识别到触发价格")
        
        if result["quantity"] is None:
            errors.append("未识别到交易数量")
        elif result["quantity"] <= 0:
            errors.append("交易数量必须大于0")
        
        if result["price_type"] == "limit" and result["limit_price"] is None:
            errors.append("设置了限价单但未识别到限价")
        
        return {
            "valid": len(errors) == 0,
            "message": "; ".join(errors) if errors else "解析成功"
        }


if __name__ == "__main__":
    agent = IntentAgent()
    test_input = "当茅台跌破1400时买入100股"
    print("测试输入:", test_input)
    result = agent.parse_sync(test_input)
    print("解析结果:")
    print("  成功:", result["success"])
    print("  动作:", result["action"])
    print("  股票名称:", result["symbol_name"])
    print("  股票代码:", result["symbol"])
    print("  条件类型:", result["condition"])
    print("  触发价格:", result["condition_value"])
    print("  数量:", result["quantity"])
    print("  消息:", result["message"])
