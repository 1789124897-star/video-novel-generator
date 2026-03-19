from typing import Dict
import logging
from pathlib import Path

from core.config import Settings
from core.paths import PathConfig

logger = logging.getLogger(__name__)

class NovelPrompt:
    def __init__(self, settings: Settings, paths: PathConfig, kernel: str):
        self.paths = paths
        settings = settings
        self.theme = settings.NOVEL_STORY_THEME
        self.kernel = kernel
        self.base_prompt = self._load_base_prompt()

    def _load_base_prompt(self) -> str:
        prompt_path: Path = self.paths.theme_novel_prompt
        if not prompt_path.exists():
            logger.info(f"novel_prompt.txt not found: {prompt_path}")
            raise FileNotFoundError(f"novel_prompt.txt not found: {prompt_path}")
        content = prompt_path.read_text(encoding="utf-8").strip()
        if not content:
            logger.info("novel_prompt.txt is empty")
            raise ValueError("novel_prompt.txt is empty")
        return content

    def get_stage_prompt(self, stage_info: Dict, previous_summary: str = "", current_content: str = "") -> str:
        word_range = stage_info['word_hint']
        stage_prompt = (
            f"【不可违背的叙事内核锚点】\n{self.kernel}\n\n"
            f"所有情节、人物动机、预言、核心事件、信物、空间异常等必须严格与以上内核一致，"
            f"不得任何改动或偏离。\n\n"
            f"{self.base_prompt.format(theme=self.theme)}\n\n"
            f"【当前写作阶段】{stage_info['name']}\n"
            f"【章节范围】{stage_info['chapter_range']}\n"
            f"【本阶段严格字数要求】必须控制在{word_range}字（纯中文字符，不计标点空格）。\n"
            f"【核心任务】{stage_info['task']}\n\n"
        )

        if previous_summary:
            stage_prompt += f"【前情摘要】\n{previous_summary}\n\n"

        if current_content:
            stage_prompt += (
                f"【已生成内容（请无缝接续）】\n{current_content}\n\n"
                f"请继续本阶段写作，从以上内容自然接续，扩展细节、心理描写或环境描写，"
                f"直到本阶段总字数达到{word_range}的要求。\n"
            )
        else:
            stage_prompt += "请开始本阶段写作。\n"

        stage_prompt += (
            "\n严格要求：\n"
            "- 直接输出小说正文，不要任何解释、说明、章节标题或统计。\n"
            "- 保持文学性、压抑氛围、不可靠叙事。\n"
            "- 结尾不要强行收束，为后续阶段留余地（除非是最终阶段）。\n"
            "- 必须满足字数硬性要求！"
        )
        return stage_prompt