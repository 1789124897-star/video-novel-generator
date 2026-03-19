from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips
import logging
from pathlib import Path
from typing import List
from core.config import Settings
from core.paths import PathConfig
import multiprocessing  

logger = logging.getLogger(__name__)

class VIDEO_PIPELINE:

    def __init__(self, settings: Settings, paths: PathConfig):

        self.settings = settings
        self.paths = paths
        self.video_dir: Path = self.paths.video_path
        self.audio_path = self.paths.final_mixed_audio
        self.output_path: Path = self.paths.video_with_bgm

    # ---------------------------------------------------------
    # 获取有效视频路径
    # ---------------------------------------------------------
    def _collect_valid_videos(self, start_index: int, target_duration: float) -> List[Path]:

        video_paths = sorted(
            [p for p in self.video_dir.iterdir() if p.suffix.lower() in (".mp4", ".avi", ".mov")]
        )

        if not video_paths:
            raise ValueError("未找到任何视频文件")

        video_paths = video_paths[start_index:]

        if not video_paths:
            raise ValueError(f"从第{start_index+1}个文件开始后没有视频")

        logger.info(f"发现 {len(video_paths)} 个候选视频")

        total_duration = 0
        selected_paths = []

        for i, path in enumerate(video_paths, 1):

            try:

                with VideoFileClip(str(path)) as clip:

                    duration = clip.duration

                    if duration <= 0:
                        raise ValueError("视频时长异常")

                    logger.info(
                        f"[{i}/{len(video_paths)}] "
                        f"{path.name} "
                        f"时长:{duration:.2f}s "
                        f"累计:{total_duration:.2f}s"
                    )

                    selected_paths.append(path)

                    total_duration += duration

                    if total_duration >= target_duration:
                        logger.info("累计时长达到目标，停止选择视频")
                        break

            except Exception as e:
                logger.warning(f"跳过异常视频 {path.name} : {e}")

        if not selected_paths:
            raise ValueError("没有可用视频")

        return selected_paths

    # ---------------------------------------------------------
    # 主流程
    # ---------------------------------------------------------
    def auto_concat_videos_with_audio(self, start_index: int = 0):

        audio = None
        clips = []
        final_video = None

        try:

            # 读取音频
            audio = AudioFileClip(str(self.audio_path))
            target_duration = round(audio.duration, 2)

            logger.info(f"音频时长: {target_duration:.2f} 秒")

            # 收集视频
            selected_paths = self._collect_valid_videos(
                start_index=start_index,
                target_duration=target_duration
            )

            logger.info(f"最终选择 {len(selected_paths)} 个视频")

            # 打开视频
            for path in selected_paths:

                clip = VideoFileClip(str(path))

                clips.append(clip)

            # 统一 FPS
            fps = clips[0].fps or 30

            logger.info(f"统一输出帧率: {fps}")

            # 拼接
            logger.info("开始拼接视频...")

            final_video = concatenate_videoclips(
                clips,
                method="compose"
            )

            # 截断到音频长度
            if final_video.duration > target_duration:

                final_video = final_video.subclip(0, target_duration)

                logger.info("视频超过音频长度，已截断")

            # 添加音频
            final_video = final_video.set_audio(audio)

            # CPU线程
            cpu_cores = multiprocessing.cpu_count()
            threads = max(1, cpu_cores // 2)

            logger.info(f"CPU核心:{cpu_cores}  使用线程:{threads}")

            # 输出视频
            logger.info("开始导出视频...")

            final_video.write_videofile(
                str(self.output_path),
                codec="libx264",
                audio_codec="aac",
                fps=fps,
                preset="ultrafast",
                threads=threads
            )

            logger.info(f"输出完成: {self.output_path}")

        except Exception as e:

            logger.error(f"视频处理失败: {e}")

        finally:

            # 释放资源
            if audio:
                audio.close()

            if final_video:
                final_video.close()

            for c in clips:
                try:
                    c.close()
                except:
                    pass

            logger.info("资源释放完成")