from pathlib import Path
from pydantic import field_validator, PositiveFloat
from pydantic_settings import BaseSettings, SettingsConfigDict

# =====================================================
# Settings
# =====================================================

class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # ---------- 日志 ----------
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # ---------- 输出根目录 ----------
    OUTPUT_DIR: Path = Path("output")

    # ---------- 小说生成 ----------
    NOVEL_API_KEY: str
    NOVEL_API_URL: str

    NOVEL_MODEL: str = "deepseek-v3-1-terminus"
    NOVEL_STORY_THEME: str = "仵作之死"

    NOVEL_TEMPERATURE: float = 0.5
    NOVEL_TOP_P: float = 0.92
    NOVEL_MAX_TOKENS: int = 12000

    NOVEL_PRESENCE_PENALTY: float = 0.4
    NOVEL_FREQUENCY_PENALTY: float = 0.4

    # ---------- TTS ----------
    TENCENT_SECRET_ID: str
    TENCENT_SECRET_KEY: str
    TENCENT_REGION: str = "ap-guangzhou"

    TTS_VOICE_ID: int = 601000
    TTS_SPEED: int = 0
    TTS_VOLUME: int = 5
    TTS_SAMPLE_RATE: int = 24000
    TTS_CODEC: str = "mp3"

    BGM_VOLUME_RATIO: PositiveFloat = 0.3

    MAX_SEGMENT_LENGTH: int = 140
    MIN_HOPE_LENGTH: int = 55
    MIN_FORCE_MERGE_LENGTH: int = 35

    SLEEP_BETWEEN_REQUESTS: PositiveFloat = 0.2

    # ---------- 文本分割规则 ----------
    STRONG_END: str = r"[。？！…～]"
    MEDIUM_SPLIT: str = r"[；：—━]"
    WEAK_SPLIT: str = r"[，、]"

    # ---------- 爬虫 ----------
    TARGET_URL: str
    BROWSER_PATH: Path

    HEADLESS: bool = False
    TIMEOUT: int = 120
    POLL_INTERVAL: float = 1.0


    # ---------- 字段验证 ----------

    @field_validator("TTS_SPEED")
    def validate_speed(cls, v):
        if not -2 <= v <= 6:
            raise ValueError("TTS_SPEED must be between -2 and 6")
        return v

    @field_validator("TTS_VOLUME")
    def validate_volume(cls, v):
        if not 0 <= v <= 10:
            raise ValueError("TTS_VOLUME must be between 0 and 10")
        return v

    @field_validator("BGM_VOLUME_RATIO")
    def validate_bgm_ratio(cls, v):
        return max(0.0, min(1.0, v))

    @field_validator("NOVEL_TEMPERATURE")
    def check_temperature(cls, v):
        if not 0 < v < 2:
            raise ValueError("NOVEL_TEMPERATURE must be between 0 and 2")
        return v

    @field_validator("NOVEL_MAX_TOKENS")
    def check_positive(cls, v):
        if v <= 0:
            raise ValueError("NOVEL_MAX_TOKENS must be positive")
        return v

    @field_validator("NOVEL_TOP_P")
    def check_top_p(cls, v):
        if not 0 <= v <= 1:
            raise ValueError("NOVEL_TOP_P must be between 0 and 1")
        return v

    @field_validator("NOVEL_FREQUENCY_PENALTY", "NOVEL_PRESENCE_PENALTY")
    def check_penalty(cls, v):
        if not -2 <= v <= 2:
            raise ValueError("Penalty must be between -2 and 2")
        return v
