from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    # 使用绝对路径，避免 uvicorn --reload 时工作目录变化导致读取到错误的 .env
    model_config = SettingsConfigDict(env_file=str(ENV_PATH), env_file_encoding="utf-8", extra="ignore")

    # SQL Server（Windows 身份验证模式；不需要用户名/密码）
    database_url: str = (
        "mssql+pyodbc:///?odbc_connect=DRIVER%3D%7BODBC+Driver+17+for+SQL+Server%7D%3BSERVER%3Dlocalhost%3BTrusted_Connection%3Dyes%3BTrustServerCertificate%3Dyes"
    )
    news_api_key: str = ""
    default_news_query: str = "China"
    newsapi_base: str = "https://newsapi.org/v2"

    # LLM 抽取模式：mock（默认）或 dashscope（需要你购买/开通的 API Key）
    llm_mode: str = "mock"
    llm_model: str = "qwen-plus"
    dashscope_api_key: str = ""
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_temperature: float = 0.2

    # DingTalk Webhook（告警/边缘上报用；MVP：不强制加签）
    dingtalk_webhook_url: str = ""
    dingtalk_secret: str = ""

    # 边缘侧调用后端时的简单共享密钥（可选）
    edge_shared_secret: str = ""

    # JWT（用户系统）
    jwt_secret: str = "truthlens-dev-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080

    # 分析策略：local（默认）| tongyi_agent（百炼工作流占位，可接 TONGYI_WORKFLOW_URL）
    analysis_mode: str = "local"
    tongyi_workflow_url: str = ""

    # 可选：本地训练模型目录（预留，见 guidance 小模型融合；未实现推理时不影响评分）
    ml_model_path: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
