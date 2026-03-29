"""
策略持久化存储模块
支持保存、加载、删除、列表用户策略
"""

import json
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional


class StrategyStorage:
    """策略存储管理器"""
    
    def __init__(self, storage_dir="data/strategies"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
    
    def save_strategy(self, name: str, code: str, description: str = "") -> Dict:
        """
        保存策略
        
        Args:
            name: 策略名称
            code: 策略代码
            description: 策略描述
        
        Returns:
            保存的策略信息
        """
        # 清理文件名
        safe_name = self._sanitize_name(name)
        file_path = self.storage_dir / f"{safe_name}.json"
        
        strategy_data = {
            "name": name,
            "code": code,
            "description": description,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "version": 1
        }
        
        # 如果文件已存在，保留创建时间
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                old_data = json.load(f)
                strategy_data["created_at"] = old_data.get("created_at", strategy_data["created_at"])
                strategy_data["version"] = old_data.get("version", 0) + 1
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(strategy_data, f, ensure_ascii=False, indent=2)
        
        return strategy_data
    
    def load_strategy(self, name: str) -> Optional[Dict]:
        """
        加载策略
        
        Args:
            name: 策略名称
        
        Returns:
            策略数据，不存在则返回 None
        """
        safe_name = self._sanitize_name(name)
        file_path = self.storage_dir / f"{safe_name}.json"
        
        if not file_path.exists():
            return None
        
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def list_strategies(self) -> List[Dict]:
        """
        列出所有策略
        
        Returns:
            策略列表（不含代码内容，只含元数据）
        """
        strategies = []
        
        for file_path in self.storage_dir.glob("*.json"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    strategies.append({
                        "name": data.get("name", file_path.stem),
                        "description": data.get("description", ""),
                        "created_at": data.get("created_at", ""),
                        "updated_at": data.get("updated_at", ""),
                        "version": data.get("version", 1)
                    })
            except Exception as e:
                print(f"读取策略失败 {file_path}: {e}")
        
        # 按更新时间倒序
        strategies.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        return strategies
    
    def delete_strategy(self, name: str) -> bool:
        """
        删除策略
        
        Args:
            name: 策略名称
        
        Returns:
            是否删除成功
        """
        safe_name = self._sanitize_name(name)
        file_path = self.storage_dir / f"{safe_name}.json"
        
        if file_path.exists():
            file_path.unlink()
            return True
        return False
    
    def update_strategy(self, name: str, code: str, description: str = None) -> Optional[Dict]:
        """
        更新策略
        
        Args:
            name: 策略名称
            code: 新代码
            description: 新描述（可选）
        
        Returns:
            更新后的策略数据
        """
        existing = self.load_strategy(name)
        if not existing:
            return None
        
        existing["code"] = code
        if description is not None:
            existing["description"] = description
        existing["updated_at"] = datetime.now().isoformat()
        existing["version"] = existing.get("version", 0) + 1
        
        safe_name = self._sanitize_name(name)
        file_path = self.storage_dir / f"{safe_name}.json"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
        
        return existing
    
    def _sanitize_name(self, name: str) -> str:
        """清理文件名"""
        # 移除非法字符
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            name = name.replace(char, '_')
        return name.strip()


# 全局实例
strategy_storage = StrategyStorage()
