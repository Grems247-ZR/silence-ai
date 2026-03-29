"""
API密钥安全管理
使用 Fernet 对称加密存储敏感信息
"""

import os
import base64
from cryptography.fernet import Fernet
from pathlib import Path
import json


class SecurityManager:
    """API密钥加密管理"""
    
    def __init__(self):
        # 从环境变量获取密钥，或生成新的
        self.key = os.environ.get("SILENCE_AI_KEY")
        if not self.key:
            # 尝试从文件读取
            key_file = Path("data/.secret_key")
            if key_file.exists():
                with open(key_file, 'r') as f:
                    self.key = f.read().strip()
            else:
                # 生成新密钥
                self.key = Fernet.generate_key().decode()
                key_file.parent.mkdir(exist_ok=True)
                with open(key_file, 'w') as f:
                    f.write(self.key)
                # 设置权限（仅当前用户可读）
                key_file.chmod(0o600)
        
        self.cipher = Fernet(self.key.encode())
    
    def encrypt_token(self, plain_text: str) -> str:
        """加密"""
        if not plain_text:
            return ""
        encrypted = self.cipher.encrypt(plain_text.encode())
        return base64.urlsafe_b64encode(encrypted).decode()
    
    def decrypt_token(self, cipher_text: str) -> str:
        """解密"""
        if not cipher_text:
            return ""
        encrypted = base64.urlsafe_b64decode(cipher_text.encode())
        decrypted = self.cipher.decrypt(encrypted)
        return decrypted.decode()
    
    def encrypt_dict(self, data: dict) -> dict:
        """加密字典中的所有字符串值"""
        result = {}
        for key, value in data.items():
            if isinstance(value, str):
                result[key] = self.encrypt_token(value)
            elif isinstance(value, dict):
                result[key] = self.encrypt_dict(value)
            else:
                result[key] = value
        return result
    
    def decrypt_dict(self, data: dict) -> dict:
        """解密字典中的所有加密值"""
        result = {}
        for key, value in data.items():
            if isinstance(value, str) and value:
                try:
                    result[key] = self.decrypt_token(value)
                except:
                    result[key] = value
            elif isinstance(value, dict):
                result[key] = self.decrypt_dict(value)
            else:
                result[key] = value
        return result


class CredentialStorage:
    """凭证存储"""
    
    def __init__(self):
        self.security = SecurityManager()
        self.cred_file = Path("data/credentials.json")
    
    def save_broker_config(self, broker_type: str, config: dict) -> bool:
        """保存券商配置"""
        try:
            # 加密敏感信息
            encrypted = self.security.encrypt_dict(config)
            
            # 加载现有配置
            if self.cred_file.exists():
                with open(self.cred_file, 'r') as f:
                    all_configs = json.load(f)
            else:
                all_configs = {}
            
            all_configs[broker_type] = encrypted
            
            with open(self.cred_file, 'w') as f:
                json.dump(all_configs, f, indent=2)
            
            return True
        except Exception as e:
            print(f"保存配置失败: {e}")
            return False
    
    def load_broker_config(self, broker_type: str) -> dict:
        """加载券商配置"""
        try:
            if not self.cred_file.exists():
                return {}
            
            with open(self.cred_file, 'r') as f:
                all_configs = json.load(f)
            
            encrypted = all_configs.get(broker_type, {})
            return self.security.decrypt_dict(encrypted)
        except Exception as e:
            print(f"加载配置失败: {e}")
            return {}
    
    def delete_broker_config(self, broker_type: str) -> bool:
        """删除券商配置"""
        try:
            if not self.cred_file.exists():
                return True
            
            with open(self.cred_file, 'r') as f:
                all_configs = json.load(f)
            
            if broker_type in all_configs:
                del all_configs[broker_type]
                
                with open(self.cred_file, 'w') as f:
                    json.dump(all_configs, f, indent=2)
            
            return True
        except Exception as e:
            print(f"删除配置失败: {e}")
            return False


# 全局实例
credential_storage = CredentialStorage()
