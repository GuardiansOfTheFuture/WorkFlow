"""
3DForge 配置管理
从环境变量和配置文件加载配置
"""

import os
from pathlib import Path
from pydantic import BaseModel
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class LLMConfig(BaseModel):
    """LLM 配置"""
    provider: str = "mimo"  # mimo / openai / rule-based
    model: str = "mimo-v2.5-pro"
    api_key: str = ""
    base_url: str = ""
    temperature: float = 0.3
    max_tokens: int = 4096

    def __init__(self, **data):
        super().__init__(**data)
        # 自动检测可用的 API Key
        if not self.api_key:
            self.api_key = os.getenv("MIMO_API_KEY", "") or os.getenv("OPENAI_API_KEY", "")
        if not self.base_url:
            self.base_url = os.getenv("MIMO_BASE_URL", "https://api.xiaomi.com/v1")


class SearchConfig(BaseModel):
    """搜索配置"""
    provider: str = "duckduckgo"
    serpapi_key: str = ""
    tavily_key: str = ""
    max_results: int = 10
    timeout: int = 5000

    def __init__(self, **data):
        super().__init__(**data)
        self.serpapi_key = os.getenv("SERPAPI_KEY", "")
        self.tavily_key = os.getenv("TAVILY_API_KEY", "")


class QualityConfig(BaseModel):
    """质量保证配置"""
    min_score: float = 7.0
    max_retries: int = 3
    weights: dict = {
        "requirement_match": 0.30,
        "reference_accuracy": 0.25,
        "code_quality": 0.20,
        "aesthetics": 0.15,
        "diy_friendliness": 0.10,
    }


class WorkflowConfig(BaseModel):
    """工作流配置"""
    default_template: str = "character_flow"
    max_execution_time: int = 120  # 秒


class AppConfig(BaseModel):
    """应用总配置"""
    app_name: str = "3DForge"
    version: str = "0.1.0"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list = ["http://localhost:5173", "http://localhost:3000"]

    llm: LLMConfig = LLMConfig()
    search: SearchConfig = SearchConfig()
    quality: QualityConfig = QualityConfig()
    workflow: WorkflowConfig = WorkflowConfig()


# 全局配置实例
config = AppConfig()
