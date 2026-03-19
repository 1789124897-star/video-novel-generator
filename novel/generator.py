import json
import time
import requests
import logging
import sys
from pathlib import Path
from typing import List, Dict, Optional

from core.config import Settings
from core.paths import PathConfig
from novel.prompt import NovelPrompt

logger = logging.getLogger(__name__)

class NovelGenerator:
    def __init__(self, prompt: NovelPrompt, paths: PathConfig, settings: Settings):
        self.settings = settings
        self.prompt = prompt
        self.paths = paths
        self.session = requests.Session()
        self.history_messages: List[dict] = []
        self.load_history()

    def load_history(self):
        if self.paths.history_file.exists():
            with open(self.paths.history_file, "r", encoding="utf-8") as f:
                self.history_messages = json.load(f)
            logger.info("Loaded %d history messages", len(self.history_messages))

    def save_history(self):
        with open(self.paths.history_file, "w", encoding="utf-8") as f:
            json.dump(self.history_messages, f, ensure_ascii=False, indent=2)

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.settings.NOVEL_API_KEY}",
            "Content-Type": "application/json"
        }

    def _build_payload(self, user_content: str) -> dict:
        system_content = (
            "你是一位极其严谨的长篇小说家。你的写作必须遵守以下【格式红线】，否则将被判定为废稿：\n"
            "1. 全文严禁使用任何形式的圆括号（）或方括号[]。所有心理活动必须直接书写，禁止标注。\n"
            "2. 必须使用标准标点符号，禁止无标点长句。每个句子必须以句号、问号或感叹号结尾。长句内部需用逗号分隔意群，确保句子结构清晰，适合朗读。\n"
            "   错误示例：“我推开门走进房间看见她坐在那里”\n"
            "   正确示例：“我推开门，走进房间，看见她坐在那里。”\n"
            "3. 你的目标是详细扩写细节。如果内容太短，请增加环境描写和感官细节，严禁跳过剧情。\n"
            "4. 必须使用标准简体中文，严禁繁体。"
        )
        messages = [{"role": "system", "content": system_content}]
        messages.extend(self.history_messages)
        messages.append({"role": "user", "content": user_content})
        return {
            "model": self.settings.NOVEL_MODEL,
            "messages": messages,
            "temperature": self.settings.NOVEL_TEMPERATURE,
            "top_p": self.settings.NOVEL_TOP_P,
            "max_tokens": self.settings.NOVEL_MAX_TOKENS,
            "presence_penalty": self.settings.NOVEL_PRESENCE_PENALTY,
            "frequency_penalty": self.settings.NOVEL_FREQUENCY_PENALTY,
            "stream": False,
        }

    def _single_generate(self, prompt: str, max_retries: int = 3) -> str:
        for attempt in range(max_retries):
            try:
                payload = self._build_payload(prompt)
                response = self.session.post(
                    self.settings.NOVEL_API_URL,
                    headers=self._headers(),
                    json=payload,
                    timeout=180,
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"].strip()
                self.history_messages.append({"role": "user", "content": prompt})
                self.history_messages.append({"role": "assistant", "content": content})
                self.save_history()
                return content
            except Exception as e:
                logger.warning("Attempt %d failed: %s", attempt+1, e)
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise
        raise RuntimeError(f"Failed after {max_retries} attempts")

    def _generate_summary(self, text: str) -> str:
        summary_prompt = (
            "请用不超过200字，总结以下小说片段的结尾状态：\n"
            "1. 主要人物的心理状态\n"
            "2. 当前的悬念和未解之谜\n"
            "3. 空间环境和信物的异常表现\n"
            "4. 故事即将发展的方向\n\n"
            "请用简洁、连贯的语言总结，直接输出摘要内容。\n\n"
            f"文本片段：\n{text[-3000:]}"
        )
        summary = self._single_generate(summary_prompt, max_retries=2)
        return summary.strip()

    def generate_novel(self, target_words: int = 8000) -> str:
        logger.info("Starting staged novel generation, target ~%d words", target_words)

        STAGES = [
            {
                "name": "起",
                "chapter_range": "第1–2章",
                "word_hint": "1400–1600",
                "task": "氛围建立、预言出现、空间首次异常、信物登场、不可靠叙事启动",
            },
            {
                "name": "承",
                "chapter_range": "第3–6章",
                "word_hint": "2800–3000",
                "task": "迷恋滋生、自我欺骗、双男主介入、线索增殖但不解释",
            },
            {
                "name": "转",
                "chapter_range": "第7–9章",
                "word_hint": "2000–2200",
                "task": "偏执爆发、认知崩塌、局部真相拼接、关键反转",
            },
            {
                "name": "合",
                "chapter_range": "第10–11章",
                "word_hint": "1400–1600",
                "task": "同化完成、双男主退场、新闯入者、宿命闭环",
            }
        ]

        full_content = ""
        previous_summary = ""

        for idx, stage in enumerate(STAGES, 1):
            logger.info("Stage %d: 【%s】", idx, stage["name"])
            word_range = stage["word_hint"]
            min_words_str, max_words_str = word_range.split("–")
            min_words = int(min_words_str)
            max_words = int(max_words_str)

            stage_content = ""
            max_continue_rounds = 3
            for continue_idx in range(max_continue_rounds + 1):
                if continue_idx == 0:
                    stage_prompt = self.prompt.get_stage_prompt(stage, previous_summary)
                else:
                    stage_prompt = self.prompt.get_stage_prompt(stage, previous_summary, stage_content)
                try:
                    part_content = self._single_generate(stage_prompt)
                    stage_content += "\n\n" + part_content if stage_content else part_content
                    current_len = len(stage_content)
                    logger.info("Stage %d - round %d length: %d (target %d–%d)",
                                idx, continue_idx+1, current_len, min_words, max_words)
                    if current_len >= min_words:
                        break
                except Exception as e:
                    logger.error("Stage %d generation failed: %s", idx, e)
                    raise

            full_content += stage_content + "\n\n"
            self.paths.part_file(idx).write_text(stage_content, encoding="utf-8")
            previous_summary = self._generate_summary(stage_content)
            logger.info("Stage %d completed, length: %d", idx, len(stage_content))

        logger.info("All stages completed, total length: %d", len(full_content))
        return full_content