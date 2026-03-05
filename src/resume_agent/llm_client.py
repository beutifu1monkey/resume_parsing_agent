import json
import requests
from .config import Settings


class LLMClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict:
        url = f"{self.settings.qwen_base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": self.settings.qwen_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0,
            #定义返回模板
            "response_format": {"type": "json_object"},
        }
        headers = {
            "Authorization": f"Bearer {self.settings.qwen_api_key}",
            "Content-Type": "application/json",
        }
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            print("HTTP 400 ERROR DETAIL:", response.text)
            raise e
        data = response.json()
        content = data["choices"][0]["message"].get("content", "{}")
        return json.loads(content)
