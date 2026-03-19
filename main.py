#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

from core.config import Settings
from core.paths import PathConfig
from core.logger import setup_logging

from novel.compiler import ThemeCompiler
from novel.prompt import NovelPrompt
from novel.generator import NovelGenerator

from tts.engine import TTSEngine

from crawler.srt_converter import TurboScribeTranscriber
from crawler.txt_to_srt import TxtToSrt

from video.pipeline import VIDEO_PIPELINE
from video.subtitle import SubtitleRenderer
from video.watermark import Watermark


def main():
    parser = argparse.ArgumentParser(description="视频小说生成器")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # generate-novel
    subparsers.add_parser("generate-novel", help="生成小说")

    # tts 子命令
    tts_parser = subparsers.add_parser("tts", help="TTS 相关操作")
    tts_sub = tts_parser.add_subparsers(dest="tts_command", required=True)
    tts_sub.add_parser("generate", help="完整 TTS 生成（分段合成并合并）")
    tts_sub.add_parser("mix", help="仅混音（使用已有 merged.mp3 与背景音乐混合）")

    # transcribe
    subparsers.add_parser("transcribe", help="爬取字幕")

    # make-video
    video_parser = subparsers.add_parser("make-video", help="拼接视频")
    video_parser.add_argument("--start-index", type=int, default=0, help="从第几个视频开始（0 表示第一个）")

    # subtitle
    subparsers.add_parser("subtitle", help="添加字幕")

    # watermark
    subparsers.add_parser("watermark", help="添加水印")

    args = parser.parse_args()

    # 初始化配置和日志
    settings = Settings()
    setup_logging(settings)
    paths = PathConfig.from_settings(settings)

    if args.command == "generate-novel":
        compiler = ThemeCompiler(settings = settings, paths = paths)
        try:
            kernel = compiler.compile(settings.NOVEL_STORY_THEME)
            compiler.save_kernel(kernel, paths.kernel_file)
        finally:
            compiler.close()

        prompt = NovelPrompt(settings = settings, paths = paths, kernel = kernel)
        generator = NovelGenerator(prompt = prompt, paths = paths, settings = settings)
        novel_text = generator.generate_novel()
        paths.novel_output.write_text(novel_text, encoding="utf-8")
        print(f"小说生成完成，总字数：{len(novel_text)}")

    elif args.command == "tts":
        engine = TTSEngine(settings = settings, base_dir = paths)
        if args.tts_command == "generate":
            novel_text = engine.load_novel(paths.novel_output)
            segments = engine.split_story_texts(novel_text)
            if not segments:
                print("文本切分结果为空")
                sys.exit(1)
            engine.save_preview(segments)
            print(f"文本分段完成，共 {len(segments)} 段")

            client = engine.init_client()
            failed = []
            for seg in segments:
                seg_id = seg["segment_id"]
                text = seg["text"]
                print(f"生成片段 {seg_id} ...")
                result = engine.generate_audio(client, text, seg_id)
                if result is None:
                    failed.append(seg_id)
                    print(f"片段 {seg_id} 生成失败")
            if failed:
                paths.failed_file.write_text("\n".join(map(str, failed)), encoding="utf-8")
                print(f"部分片段失败，详情见 {paths.failed_file}")
                sys.exit(1)
            engine.merge_audio_files(paths.merged_audio)
            print(f"音频合并完成: {paths.merged_audio}")

        elif args.tts_command == "mix":
            if not paths.merged_audio.exists():
                print(f"合并音频文件不存在: {paths.merged_audio}")
                sys.exit(1)
            if not paths.bgm_path.exists():
                print(f"BGM文件不存在: {paths.bgm_path}")
                sys.exit(1)
            engine.mix_voice_with_bgm(paths.merged_audio, paths.bgm_path, paths.final_mixed_audio)
            print(f"混音完成: {paths.final_mixed_audio}")

    elif args.command == "transcribe":
        if not paths.merged_audio.exists():
            print("请先生成 merged.mp3")
            sys.exit(1)
        with TurboScribeTranscriber(settings = settings, paths = paths) as transcriber:
            transcriber.transcribe(paths.merged_audio)
        converter = TxtToSrt()
        converter.convert_file(paths.crawler_unprocessed_srt, paths.crawler_cleaned_srt)
        print("字幕转换完成")

    elif args.command == "make-video":
        pipeline = VIDEO_PIPELINE(settings =settings, paths = paths)
        pipeline.auto_concat_videos_with_audio(start_index=args.start_index)

    elif args.command == "subtitle":
        renderer = SubtitleRenderer(paths = paths)
        renderer.render()

    elif args.command == "watermark":
        wm = Watermark(settings =settings, paths = paths)
        wm.add_watermark()

    else:
        parser.print_help()


if __name__ == "__main__":
    main()