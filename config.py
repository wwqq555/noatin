# -*- coding: utf-8 -*-
"""
配置管理模块
负责API密钥、模型参数等配置的加载、保存和验证
"""

import os
import json

# 默认配置
DEFAULT_CONFIG = {
    "api_key": "",
    "base_url": "https://api.deepseek.com/v1",
    "model": "deepseek-chat"
}

# 配置文件路径
CONFIG_FILE = "grader_config.json"


def _env_api_key():
    """从环境变量获取API密钥"""
    return os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""


class ConfigManager:
    """配置管理器"""

    def __init__(self):
        self.config = DEFAULT_CONFIG.copy()
        self.load()

    def load(self):
        """从文件加载配置，环境变量优先级最高"""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    self.config.update(saved)
            except Exception:
                pass
        env_key = _env_api_key()
        if env_key:
            self.config["api_key"] = env_key

    def save(self):
        """保存配置到文件"""
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    def update(self, key, value):
        """更新并持久化配置项"""
        if key in self.config:
            self.config[key] = value
            self.save()
            return True
        return False

    def is_ready(self):
        """检查是否已配置API密钥"""
        return bool(self.config.get("api_key"))

    @staticmethod
    def get_registration_guide():
        """获取API注册指引"""
        return (
            "【API密钥注册指引】\n"
            "本系统需要调用大语言模型API进行作文批改，推荐：\n\n"
            "1. DeepSeek（推荐，国内访问稳定）\n"
            "   官网：https://platform.deepseek.com\n"
            "   注册后领取免费额度，创建API密钥\n\n"
            "2. 阿里通义千问\n"
            "   官网：https://dashscope.aliyun.com\n\n"
            "3. 百度文心一言\n"
            "   官网：https://yiyan.baidu.com\n\n"
            "获取API密钥后可在系统设置中配置，或设置环境变量：\n"
            "   set DEEPSEEK_API_KEY=你的密钥"
        )

    def get_info(self):
        """获取当前配置摘要信息"""
        key = self.config.get("api_key", "")
        masked = key[:6] + "****" + key[-4:] if len(key) > 10 else "未配置"
        return {
            "API状态": "已配置" if key else "未配置",
            "API地址": self.config.get("base_url", ""),
            "模型": self.config.get("model", ""),
            "密钥": masked
        }
