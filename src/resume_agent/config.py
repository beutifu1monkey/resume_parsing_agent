from dataclasses import dataclass
import os
from dotenv import load_dotenv


@dataclass
class Settings:
    qwen_api_key: str
    qwen_base_url: str
    qwen_model: str


def load_settings() -> Settings:
    load_dotenv()
    api_key = os.getenv("DASHSCOPE_API_KEY", "").strip() 
    base_url = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1").strip()
    model = os.getenv("QWEN_MODEL", "qwen-max").strip()
    return Settings(qwen_api_key=api_key, qwen_base_url=base_url, qwen_model=model)
