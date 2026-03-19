from dataclasses import dataclass
from pathlib import Path

from .config import Settings

# =====================================================
# PathConfig
# =====================================================

@dataclass(frozen=True)
class PathConfig:

    base_root: Path
    settings: Settings

    # ---------- 构造 ----------
    @classmethod
    def from_settings(cls, settings: Settings) -> "PathConfig":
        return cls(
            base_root=Path(settings.OUTPUT_DIR),
            settings=settings   
        )
    
    # ---------- 项目根目录 ----------
    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parents[1]

    # ---------- 通用工具 ----------
    def _ensure(self, path: Path) -> Path:
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    # ---------- 输出根目录 ----------
    @property
    def output(self) -> Path:
        return self._ensure(self.base_root)

    # ---------- 主题 ----------
    @property
    def theme(self) -> str:
        return self.settings.NOVEL_STORY_THEME.replace("/", "_").replace("\\", "_").strip()

    # =====================================================
    # 小说路径
    # =====================================================

    @property
    def novel_dir(self) -> Path:
        return self._ensure(self.output / "novel" / f"《{self.theme}》") 

    @property
    def kernel_file(self) -> Path:
        return self.novel_dir / "00_叙事内核.txt"

    @property
    def history_file(self) -> Path:
        return self.novel_dir / "history_messages.json"

    def part_file(self, round_num: int) -> Path:
        return self.novel_dir / f"part_{round_num:02d}.txt"

    @property
    def novel_output(self) -> Path:
        return self.novel_dir / f"《{self.theme}》.txt"

    # =====================================================
    # TTS
    # =====================================================

    @property
    def tts_dir(self) -> Path:
        return self._ensure(self.output / "tts" / f"《{self.theme}》")

    @property
    def tts_seg_list_dir(self) -> Path:
        return self._ensure(self.tts_dir / "seg_list")

    @property
    def preview_file(self) -> Path:
        return self.tts_dir / "tts_preview.txt"

    @property
    def failed_file(self) -> Path:
        return self.tts_dir / "failed_segments.txt"

    @property
    def merged_audio(self) -> Path:
        return self.tts_dir / "merged.mp3"

    @property
    def final_mixed_audio(self) -> Path:
        return self.tts_dir / "final_with_bgm.mp3"

    # =====================================================
    # 爬虫
    # =====================================================

    @property
    def crawler_dir(self) -> Path:
        return self._ensure(self.output / "crawler" / f"《{self.theme}》")

    @property
    def crawler_unprocessed_srt(self) -> Path:
        return self.crawler_dir / "unprocessed.srt"

    @property
    def crawler_cleaned_srt(self) -> Path:
        return self.crawler_dir / "cleaned.srt"

    # =====================================================
    # 视频
    # =====================================================

    @property
    def video_dir(self) -> Path:
        return self._ensure(self.output / "video" / f"《{self.theme}》")

    @property
    def video_with_bgm(self) -> Path:
        return self.video_dir / "video_bgm.mp4"

    @property
    def video_with_srt(self) -> Path:
        return self.video_dir / "video_bgm_srt.mp4"
    
    @property
    def video_with_watermark(self) -> Path:
        return self.video_dir / "video_with_watermark.mp4"

    # =====================================================
    # 素材
    # =====================================================

    @property
    def materials_dir(self) -> Path:
        return self.project_root / "Material_files"

    @property
    def video_path(self) -> Path:
        return self.materials_dir / "hamster"
    
    @property
    def bgm_path(self) -> Path:
        return self.materials_dir / "bgm.mp3"
    
    @property
    def font_path(self) -> Path:
        return "Material_files\Z-SIMHEI.TTF"
    
    # =====================================================
    # prompts
    # =====================================================

    @property
    def prompts_dir(self) -> Path:
        return self.materials_dir / "prompts"

    @property
    def theme_compiler_prompt(self) -> Path:
        return self.prompts_dir / "theme_compiler.txt"

    @property
    def theme_novel_prompt(self) -> Path:
        return self.prompts_dir / "novel_prompt.txt"