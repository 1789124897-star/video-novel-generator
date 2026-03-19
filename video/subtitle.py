from moviepy.editor import VideoFileClip, CompositeVideoClip, ImageClip
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import logging
import multiprocessing
from core.paths import PathConfig

logger = logging.getLogger(__name__)

class SubtitleRenderer:

    def __init__(self, paths: PathConfig) -> None:

        self.path = paths
        self.video_path = paths.video_with_bgm
        self.srt_path = paths.crawler_cleaned_srt
        self.output_path = paths.video_with_srt
        self.font_path = paths.font_path
        self.font_size = 40

        self.font = ImageFont.truetype(self.font_path, self.font_size)
        self.video = None
        self.subtitle_clips = []
        
    # --------------------------
    # SRT时间转秒
    # --------------------------
    def _srt_time_to_seconds(self, t: str) -> float:

        h, m, s = t.split(":")
        s, ms = s.split(",")

        return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000

    # --------------------------
    # 解析字幕
    # --------------------------
    def load_srt(self):

        content = self.srt_path.read_text(encoding="utf-8-sig")

        blocks = content.strip().split("\n\n")

        subtitles = []

        for block in blocks:

            lines = [l.strip() for l in block.split("\n") if l.strip()]

            if len(lines) < 3:
                continue

            try:
                time_line = lines[1]

                start, end = time_line.split(" --> ")

                start_sec = self._srt_time_to_seconds(start)
                end_sec = self._srt_time_to_seconds(end)

                text = " ".join(lines[2:])

                subtitles.append((start_sec, end_sec, text))

            except:
                continue

        logger.info(f"解析字幕 {len(subtitles)} 条")

        return subtitles

    # --------------------------
    # 自动换行
    # --------------------------

    def wrap_text(self, text, max_width):

        lines = []
        current = ""

        for char in text:

            bbox = self.font.getbbox(current + char)
            width = bbox[2]

            if width > max_width:

                lines.append(current)
                current = char

            else:

                current += char

        if current:
            lines.append(current)

        return lines

    # --------------------------
    # 生成字幕图片
    # --------------------------
    def create_subtitle_image(self, text, video_width):

        side_margin = 80
        stroke_width = 1

        max_width = video_width - side_margin

        lines = self.wrap_text(text, max_width)

        line_height = self.font.getbbox("测")[3] + 15

        height = line_height * len(lines) + 20

        img = Image.new("RGBA", (video_width, height), (0,0,0,0))

        draw = ImageDraw.Draw(img)

        y = 10

        for line in lines:

            bbox = self.font.getbbox(line)
            width = bbox[2]

            x = (video_width - width)//2

            draw.text(
                (x,y),
                line,
                font=self.font,
                fill="white",
                stroke_width=stroke_width,
                stroke_fill="black"
            )

            y += line_height

        return np.array(img)

    # --------------------------
    # 生成字幕clip
    # --------------------------
    def generate_subtitle_clips(self, subtitles, video_width, video_height):

        logger.info("生成字幕图层...")

        for i, (start, end, text) in enumerate(subtitles, 1):

            img = self.create_subtitle_image(text, video_width)

            clip = (
                ImageClip(img)
                .set_start(start)
                .set_end(end)
                .set_position(("center", video_height * 0.3))
            )

            self.subtitle_clips.append(clip)

            logger.info(f"{i}/{len(subtitles)}")

    # --------------------------
    # 渲染视频
    # --------------------------
    def render(self):

        if not self.video_path.exists():
            raise FileNotFoundError("视频不存在")

        if not self.srt_path.exists():
            raise FileNotFoundError("字幕不存在")

        logger.info("加载视频...")

        self.video = VideoFileClip(str(self.video_path))

        video_width, video_height = self.video.size

        logger.info(f"视频尺寸 {video_width}x{video_height}")

        subtitles = self.load_srt()

        self.generate_subtitle_clips(
            subtitles,
            video_width,
            video_height
        )

        final_video = CompositeVideoClip(
            [self.video, *self.subtitle_clips],
            size=self.video.size
        )

        cpu = multiprocessing.cpu_count()
        threads = min(8, cpu)

        logger.info(f"开始导出视频 (线程 {threads})")

        final_video.write_videofile(
            str(self.output_path),
            codec="libx264",
            audio_codec="aac",
            fps=self.video.fps,
            preset="fast",
            threads=threads,
            bitrate="5000k"
        )

        self.release()

        logger.info("视频导出完成")

    # --------------------------
    # 释放资源
    # --------------------------
    def release(self):

        if self.video:
            self.video.close()

        for clip in self.subtitle_clips:
            clip.close()

        logger.info("资源释放完成")
