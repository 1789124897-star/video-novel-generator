import base64
import math
import re
import time
import sys
import uuid
from pathlib import Path
from typing import Dict, List, Optional
import logging
from pydub import AudioSegment
from tencentcloud.common import credential
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.common.profile.http_profile import HttpProfile
from tencentcloud.tts.v20190823 import tts_client, models

from core.config import Settings
from core.paths import PathConfig

logger = logging.getLogger(__name__)

class TTSEngine:
    def __init__(self, settings: Settings, base_dir: PathConfig):
        self.settings = settings
        self.base_dir = base_dir
        self.seg_list_dir: Path = self.base_dir.tts_seg_list_dir
        self.seg_list_dir.mkdir(parents=True, exist_ok=True)
        
    def init_client(self) -> tts_client.TtsClient:
        http_profile = HttpProfile(endpoint="tts.tencentcloudapi.com", reqTimeout=30)
        client_profile = ClientProfile(httpProfile=http_profile)
        cred = credential.Credential(self.settings.TENCENT_SECRET_ID, self.settings.TENCENT_SECRET_KEY)
        client = tts_client.TtsClient(cred, self.settings.TENCENT_REGION, client_profile)
        logger.info("TTS client initialized")
        return client

    def load_novel(self, novel_path: Path) -> str:
        if not novel_path.exists():
            raise FileNotFoundError(f"Novel file not found: {novel_path}")
        return novel_path.read_text(encoding="utf-8").strip()

    def split_story_texts(self, content: str) -> List[Dict[str, str]]:
        if not content.strip():
            return []

        segments: List[str] = []
        buffer = ""
        in_quote = False

        for idx, char in enumerate(content):
            buffer += char
            if char == "“":
                in_quote = True
            elif char == "”":
                in_quote = False

            next_char = content[idx + 1] if idx + 1 < len(content) else ""

            should_split = (
                len(buffer) >= self.settings.MAX_SEGMENT_LENGTH
                or (
                    not in_quote
                    and re.match(self.settings.STRONG_END, char)
                    and next_char not in "”）)]"
                )
                or (
                    not in_quote
                    and re.match(self.settings.MEDIUM_SPLIT, char)
                    and len(buffer) >= self.settings.MIN_HOPE_LENGTH * 0.8
                )
                or (
                    not in_quote
                    and re.match(self.settings.WEAK_SPLIT, char)
                    and len(buffer) >= self.settings.MIN_HOPE_LENGTH
                )
                or (char == "”" and len(buffer) >= self.settings.MIN_HOPE_LENGTH)
            )

            if should_split:
                segments.append(buffer.strip())
                buffer = ""

        if buffer.strip():
            segments.append(buffer.strip())

        return self._merge_short_segments(segments)

    def _merge_short_segments(self, segments: List[str]) -> List[Dict[str, str]]:
        merged: List[str] = []
        current = ""
        for seg in segments:
            seg = seg.strip()
            if not seg:
                continue
            if not current:
                current = seg
                continue
            if len(seg) < self.settings.MIN_FORCE_MERGE_LENGTH:
                if len(current) + len(seg) <= self.settings.MAX_SEGMENT_LENGTH:
                    current += seg
                else:
                    merged.append(current)
                    current = seg
                continue
            if len(current) + len(seg) <= self.settings.MAX_SEGMENT_LENGTH:
                if current.endswith(("。", "！", "？", "”")):
                    merged.append(current)
                    current = seg
                else:
                    current += seg
            else:
                merged.append(current)
                current = seg
        if current:
            merged.append(current)
        return [{"segment_id": i + 1, "text": text} for i, text in enumerate(merged)]

    def save_preview(self, segments: List[Dict[str, str]]) -> Path:
        preview = self.base_dir.preview_file
        with open(preview, "w", encoding="utf-8") as f:
            for seg in segments:
                f.write(f"[{seg['segment_id']}]\n{seg['text']}\n\n")
        logger.info("Preview saved: %s", preview)
        return preview

    def generate_audio(self, client: tts_client.TtsClient, text: str, segment_id: int) -> Optional[Path]:
        file_path = self.seg_list_dir / f"segment_{segment_id:03d}.mp3"
        if file_path.exists():
            logger.info("Segment %d already exists, skip", segment_id)
            return file_path

        req = models.TextToVoiceRequest()
        req.Text = text
        req.VoiceType = self.settings.TTS_VOICE_ID
        req.Speed = self.settings.TTS_SPEED
        req.Volume = self.settings.TTS_VOLUME
        req.SampleRate = self.settings.TTS_SAMPLE_RATE
        req.Codec = self.settings.TTS_CODEC
        req.SessionId = f"seg_{segment_id}_{uuid.uuid4().hex[:8]}"

        for attempt in range(1, 4):
            try:
                resp = client.TextToVoice(req)
                if not resp.Audio:
                    raise RuntimeError("Empty audio response")
                audio = base64.b64decode(resp.Audio)
                file_path.write_bytes(audio)
                logger.info("Segment %d generated (attempt %d)", segment_id, attempt)
                return file_path
            except TencentCloudSDKException as e:
                if "InvalidParameter" in str(e):
                    logger.error("Segment %d invalid param, abort: %s", segment_id, e)
                    break
                logger.warning("Segment %d attempt %d failed: %s", segment_id, attempt, e)
                time.sleep(1.5 * attempt)
        logger.error("Segment %d failed after %d attempts", segment_id, 3)
        return None

    def merge_audio_files(self, output_file: Path) -> None:
        audio_files = []
        for file_path in self.seg_list_dir.iterdir():
            if file_path.name.startswith("segment_") and file_path.suffix == ".mp3":
                match = re.search(r"segment_(\d+)", file_path.name)
                if match:
                    idx = int(match.group(1))
                    audio_files.append((idx, file_path))
        if not audio_files:
            raise FileNotFoundError("No segment_*.mp3 files found")

        audio_files.sort(key=lambda x: x[0])

        expected = set(range(1, audio_files[-1][0] + 1))
        found = {idx for idx, _ in audio_files}
        missing = expected - found
        if missing:
            raise FileNotFoundError(f"Missing segments: {sorted(missing)}")

        logger.info(f"Found {len(audio_files)} segments, merging...")
        combined = AudioSegment.empty()
        for _, file_path in audio_files:
            combined += AudioSegment.from_file(file_path, format="mp3")

        combined.export(output_file, format="mp3")
        logger.info(f"Merged audio saved: {output_file}")

    def mix_voice_with_bgm(self, voice_path: Path, bgm_path: Path, output_path: Path) -> Optional[Path]:
        try:
            if not voice_path.exists():
                raise FileNotFoundError(f"Voice file not found: {voice_path}")
            if not bgm_path.exists():
                raise FileNotFoundError(f"BGM file not found: {bgm_path}")

            logger.info("Loading audio files...")
            voice = AudioSegment.from_file(voice_path)
            bgm = AudioSegment.from_file(bgm_path)
            logger.info(f"Voice duration: {len(voice)/1000:.2f}s, BGM duration: {len(bgm)/1000:.2f}s")

            db_change = 20 * math.log10(self.settings.BGM_VOLUME_RATIO)
            bgm = bgm + db_change
            logger.info(f"BGM volume adjusted by {db_change:.2f} dB")

            voice_duration = len(voice)
            bgm_duration = len(bgm)
            if bgm_duration < voice_duration:
                loops = math.ceil(voice_duration / bgm_duration)
                bgm = (bgm * loops)[:voice_duration]
                logger.info("BGM looped to match length")
            else:
                bgm = bgm[:voice_duration]
                logger.info("BGM trimmed to match length")

            logger.info("Mixing...")
            mixed = voice.overlay(bgm)

            output_path.parent.mkdir(parents=True, exist_ok=True)
            mixed.export(output_path, format="mp3", bitrate="320k")
            logger.info(f"Mixed audio saved: {output_path}")
            return output_path
        except Exception as e:
            logger.exception(f"Mix failed: {e}")
            if output_path.exists() and output_path.stat().st_size < 1024:
                output_path.unlink()
            return None
