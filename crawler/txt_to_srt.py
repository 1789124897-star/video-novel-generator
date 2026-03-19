import re
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class TxtToSrt:

    def __init__(self, max_len=15, min_duration=1):
        self.max_len = max_len
        self.min_duration = min_duration

    # 时间格式化
    def format_time(self, sec):
        h = int(sec // 3600)
        m = int((sec % 3600) // 60)
        s = int(sec % 60)
        return f"{h:02d}:{m:02d}:{s:02d},000"

    # 按标点 + 长度断句
    def split_text(self, text):

        parts = re.split(r"[，。！？]", text)

        result = []

        for p in parts:
            p = p.strip()
            if not p:
                continue

            if len(p) <= self.max_len:
                result.append(p)
            else:
                for i in range(0, len(p), self.max_len):
                    result.append(p[i:i+self.max_len])

        return result

    # 解析文本
    def parse(self, text):

        # 关键：把 (0:06) 强制换行
        text = re.sub(r"\((\d+:\d+)\)", r"\n(\1)", text)

        pattern = re.compile(r"\((\d+):(\d+)\)\s*(.*)")

        data = []

        for line in text.splitlines():

            line = line.strip()

            if not line:
                continue

            m = pattern.match(line)

            if not m:
                continue

            minute = int(m.group(1))
            second = int(m.group(2))
            content = m.group(3)

            time_sec = minute * 60 + second

            data.append((time_sec, content))

        return data

    # 转换
    def convert(self, text):

        data = self.parse(text)

        srt = []
        idx = 1

        for i in range(len(data)):

            start_time, content = data[i]

            if i < len(data) - 1:
                end_time = data[i + 1][0]
            else:
                end_time = start_time + 4

            sentences = self.split_text(content)

            duration = (end_time - start_time) / len(sentences)

            if duration < self.min_duration:
                duration = self.min_duration

            for j, sentence in enumerate(sentences):

                s = start_time + j * duration
                e = s + duration

                srt.append(str(idx))
                srt.append(
                    f"{self.format_time(s)} --> {self.format_time(e)}"
                )
                srt.append(sentence)
                srt.append("")

                idx += 1

        return "\n".join(srt)

    # 文件转换
    def convert_file(self, input_file, output_file):

        text = Path(input_file).read_text(encoding="utf8")

        srt = self.convert(text)

        Path(output_file).write_text(srt, encoding="utf8")

        logger.info("字幕生成完成: %s", output_file)
