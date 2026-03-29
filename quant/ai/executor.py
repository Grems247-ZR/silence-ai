"""
安全执行器
"""

import ast
from typing import Tuple


class SafeExecutor:
    """安全执行器"""
    
    FORBIDDEN_MODULES = ['os', 'sys', 'subprocess', 'socket', 'requests', 'shutil', 'pickle', 'eval', 'exec']
    ALLOWED_BUILTINS = {'abs', 'all', 'any', 'bool', 'dict', 'float', 'int', 'len', 'list', 'max', 'min', 'pow', 'range', 'round', 'set', 'str', 'sum', 'tuple', 'zip'}
    
    def validate(self, code: str) -> Tuple[bool, str]:
        """验证代码安全性"""
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name in self.FORBIDDEN_MODULES:
                            return False, f"禁止导入模块: {alias.name}"
                elif isinstance(node, ast.ImportFrom):
                    if node.module in self.FORBIDDEN_MODULES:
                        return False, f"禁止导入模块: {node.module}"
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        if node.func.id in ['eval', 'exec', '__import__']:
                            return False, f"禁止使用函数: {node.func.id}"
            return True, ""
        except SyntaxError as e:
            return False, f"语法错误: {e.msg}"
        except Exception as e:
            return False, f"验证失败: {str(e)}"


safe_executor = SafeExecutor()
