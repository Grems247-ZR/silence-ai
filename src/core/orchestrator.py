from src.agents.intent_agent import IntentAgent


class Orchestrator:
    def __init__(self):
        self.intent_agent = IntentAgent()
    
    def process_sync(self, user_input):
        result = {
            "code": None,
            "success": False,
            "data": None,
            "error": None
        }
        
        try:
            intent = self.intent_agent.parse_sync(user_input)
            
            if not intent["success"]:
                result["error"] = intent["message"]
                result["code"] = f'print("解析失败: {intent["message"]}")'
                return result
            
            result["success"] = True
            result["data"] = intent
            
            # 生成可执行的代码字符串
            code_lines = []
            code_lines.append('# 生成的交易指令代码')
            code_lines.append(f'action = "{intent["action"]}"')
            code_lines.append(f'symbol = "{intent["symbol"]}"')
            code_lines.append(f'quantity = {intent["quantity"]}')
            
            if intent["condition"] and intent["condition_value"]:
                code_lines.append(f'condition = "{intent["condition"]}"')
                code_lines.append(f'trigger_price = {intent["condition_value"]}')
                code_lines.append('print(f"条件单已创建: 当价格 {condition} {trigger_price} 时执行 {action} {symbol} {quantity}股")')
            else:
                code_lines.append(f'print(f"立即执行 {action} {symbol} {quantity}股")')
            
            result["code"] = "\n".join(code_lines)
            
        except Exception as e:
            result["error"] = str(e)
            result["code"] = f'print("错误: {e}")'
        
        return result


if __name__ == "__main__":
    orchestrator = Orchestrator()
    result = orchestrator.process_sync("当茅台跌破1400时买入100股")
    print("处理结果:")
    print("  成功:", result["success"])
    if result["code"]:
        print("\n生成的代码:")
        print(result["code"])
    if result["error"]:
        print("  错误:", result["error"])
