import subprocess
import logging
from pydub import AudioSegment
import math
from core.config import Settings
from core.paths import PathConfig

logger = logging.getLogger(__name__)
class Watermark:
    
    def __init__(self, settings: Settings, paths: PathConfig) -> None:
        self.paths = paths
        self.settings = settings

    def _get_audio_duration(self) -> int:
        """获取音频时长"""
        audio = AudioSegment.from_file(self.paths.merged_audio)
        return math.ceil(len(audio) / 1000 / 60)

    def _build_drawtext(self, text, size, color, x, y, alpha=1.0):
        color_str = f"{color}@{alpha}" if alpha < 1.0 else color
        font_path = self.paths.font_path
        return (
            f"drawtext=fontfile='{font_path}':text='{text}':"
            f"fontsize={size}:fontcolor={color_str}:x={x}:y={y}"
        )

    def add_watermark(self):

        duration = self._get_audio_duration()
        input_v = self.paths.video_with_srt
        output_v = self.paths.video_with_watermark
        
        if not input_v.exists(): 
            raise FileNotFoundError(f"输入视频不存在: {input_v}")

        # 构造滤镜链
        filters = [
            self._build_drawtext(f"《 {self.settings.NOVEL_STORY_THEME} 》", 90, "0x791E1E", "(w-text_w)/2", 80),
            self._build_drawtext(f"全文{duration}分钟", 60, "0x000000", "(w-text_w)/2", 180),
            self._build_drawtext("已完结", 60, "0x000000", "(w-text_w)/2", 250),
            self._build_drawtext("小说纯属虚构 请勿模仿", 50, "0x000000", "(w-text_w)/2", "(h-80-text_h)"),
            self._build_drawtext("@萧薰儿的霸道男友", 50, "0x87CEFA", "(w-40-text_w)", "(h-200-text_h)", alpha=0.5)
        ]
        
        filter_complex = ",".join(filters)

        # 执行命令
        cmd = [
            "ffmpeg", "-i", input_v,
            "-vf", filter_complex,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "copy", "-y", output_v
        ]

        try:
            logger.info("开始添加水印...")
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            logger.info(f"水印添加成功: {output_v}")
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg 执行失败，错误信息：\n{e.stderr}")
            raise
