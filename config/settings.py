"""
应用配置管理
使用 pydantic-settings 管理配置，支持从环境变量读取
"""
import os
from pydantic_settings import BaseSettings
from pydantic import ConfigDict, computed_field
from typing import Optional
from pathlib import Path

class Settings(BaseSettings):
    """应用配置"""

    # Pydantic V2 配置
    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # OpenAI 配置
    openai_api_key: str = os.environ.get("GUIJILIUDONG_AUTH_TOKEN", "")
    openai_model: str = "Qwen/Qwen3-32B"
    openai_base_url: Optional[str] = "https://api.siliconflow.cn/v1"

    # Ollama 配置 (用于本地模型)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_embedding_model: str = "nomic-embed-text"

    # Embedding 配置
    embedding_backend: str = "openai"  # openai, ollama, siliconflow
    embedding_model: str = "text-embedding-3-small"
    embedding_dimension: int = 1536

    # 向量数据库配置
    vector_store_type: str = "chromadb"  # chromadb, qdrant
    chroma_persist_dir: str = "./data/chroma"
    chroma_collection_name: str = "mindmate"

    # 新闻源配置 (保留现有配置)
    cctv_economy_url_template: str = (
        "https://news.cctv.com/2019/07/gaiban/cmsdatainterface/"
        "page/economy_zixun_{page}.jsonp"
    )
    default_page_count: int = 3

    # 输出配置
    output_dir: str = "outputs"
    data_dir: str = "./data"
    upload_dir: str = "./data/uploads"
    report_filename_template: str = "economy_report_{date}.html"

    # LLM 分析配置
    batch_size: int = 5
    max_retries: int = 3
    timeout: int = 30

    # RAG 配置
    rag_chunk_size: int = 1000
    rag_chunk_overlap: int = 200
    rag_top_k: int = 5
    rag_max_context_tokens: int = 4000

    # MCP 配置
    mcp_router_enabled: bool = True
    mcp_server_port: int = 8000
    mcp_servers: list = []

    # API 配置
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = False

    # 请求配置
    request_timeout: int = 10
    request_headers: dict = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    # 日志配置
    log_level: str = "INFO"
    log_file: str = "./logs/mindmate.log"

    @property
    def output_path(self) -> Path:
        return Path(self.output_dir)

    @property
    def data_path(self) -> Path:
        return Path(self.data_dir)

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)

    def ensure_output_dir(self) -> Path:
        self.output_path.mkdir(parents=True, exist_ok=True)
        return self.output_path

    def ensure_data_dir(self) -> Path:
        self.data_path.mkdir(parents=True, exist_ok=True)
        return self.data_path


# 全局配置实例
settings = Settings()
