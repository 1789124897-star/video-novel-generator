import logging
from pathlib import Path

import requests

from core.config import Settings
from core.paths import PathConfig

logger = logging.getLogger(__name__)

class ThemeCompiler:
    def __init__(self, settings: Settings, paths: PathConfig):
        self.settings = settings
        self.paths = paths
        self.session = requests.Session()

    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def compile(self, theme: str, timeout: int = 120) -> str:
        """
        根据主题编译叙事内核。
        """
        prompt_path: Path = self.paths.theme_compiler_prompt

        if not prompt_path.exists():
            logger.error(f"theme_compiler.txt not found: {prompt_path}")
            raise FileNotFoundError(f"theme_compiler.txt not found: {prompt_path}")

        base_prompt = prompt_path.read_text(encoding="utf-8").strip()
        if not base_prompt:
            logger.error("theme_compiler.txt is empty")
            raise ValueError("theme_compiler.txt is empty")

        try:
            final_prompt = base_prompt.format(theme=theme)
        except KeyError as e:
            raise ValueError(f"The template variables do not match, missing: {e}")
        
        payload = {
            "model": self.settings.NOVEL_MODEL,
            "messages": [
                {"role": "system", "content": "你是小说主题与叙事内核设计专家。"},
                {"role": "user", "content": final_prompt},
            ],
            "temperature": 0.6,
            "max_tokens": 3000,
        }

        logger.info("Starting kernel compilation, theme: %s...", theme)

        try:
            resp = self.session.post(
                url=self.settings.NOVEL_API_URL,
                headers={
                    "Authorization": f"Bearer {self.settings.NOVEL_API_KEY}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            kernel = self._extract_content(data)
            return kernel
        except Exception as e:
            logger.exception("Failed to compile theme")
            raise

    def _extract_content(self, data: dict) -> str:
            try:
                choices = data.get("choices")
                if choices and isinstance(choices, list):
                    choice = choices[0]
                    
                    message = choice.get("message")
                    if message and "content" in message:
                        return message["content"].strip()
                    
                    if "text" in choice:
                        return choice["text"].strip()

                if "content" in data:
                    return data["content"].strip()

            except Exception as e:
                logger.error(f"Parse response content failed: {e}")

            logger.error(f"Unknown API response structure: {data}")
            raise ValueError(f"Unexpected API response format. Data summary: {data}")
    
    def save_kernel(self, kernel: str, output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(kernel, encoding="utf-8")
        logger.info("Kernel saved: %s", output_path)
        return output_path
    
    def close(self):
        self.session.close()