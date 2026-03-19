# Video Novel Generator

从“故事主题”到“短视频成品”的全自动内容生产流水线。
输入一句话主题，即可生成完整小说、配音、字幕及短视频。

只需输入一句话主题，例如：

> 仵作之死

系统即可自动完成：

- 小说生成（结构化剧情）
- AI 配音（腾讯云 TTS）
- 自动字幕（SRT）
- 视频剪辑 + 字幕 + 水印

最终输出：**可直接发布的短视频内容**

---

## 项目亮点

- **全流程自动化**：从文本到视频一键生成，无需人工干预  
- **模块化架构设计**：高内聚低耦合，便于扩展与维护  
- **配置驱动系统**：基于 Pydantic 的环境配置管理  
- **工程级流水线（Pipeline）设计**：支持多阶段处理与组合  
- **真实业务场景导向**：适用于短视频内容生产与自动化运营  

---

## 核心功能

### AI 小说生成（结构化叙事）
- 基于大语言模型（LLM）自动生成长篇故事
- 内置「起-承-转-合」结构控制剧情节奏
- 支持自定义主题输入

### 工业级语音合成
- 对接腾讯云 TTS
- 长文本自动切分，避免接口限制
- 多音频自动拼接
- 支持背景音乐（BGM）混音

### 自动字幕生成
- 基于浏览器自动化（DrissionPage）
- 从 Web 端获取高精度转录数据
- 自动生成标准 `.srt` 字幕文件

### 视频自动合成流水线
- 视频素材随机 / 顺序拼接
- 自动字幕渲染（智能换行）
- 支持动态水印添加
- 输出完整短视频文件


## 项目结构

```Plaintext
video_novel_generator/
├── core/                  # 【核心层】配置与路径管理
│   ├── config.py          # 环境变量与全局配置 (Pydantic)
│   ├── paths.py           # 集中式路径管理逻辑
│   └── logger.py          # 日志系统
├── novel/                 # 【文学层】小说创作引擎
│   ├── compiler.py        # 叙事内核编译器
│   ├── generator.py       # 小说正文生成器
│   └── prompt.py          # 提示词管理
├── tts/                   # 【音频层】语音合成
│   └── engine.py          # 腾讯云 TTS 调用与混音
├── crawler/               # 【数据层】字幕转录
│   ├── srt_converter.py   # Web 自动化转录工具
│   └── txt_to_srt.py      # 字幕格式转换器
├── video/                 # 【合成层】视频后期
│   ├── pipeline.py        # 视频素材拼接流水线
│   ├── subtitle.py        # 字幕渲染器
│   └── watermark.py       # 水印压制工具
├── Material_files/        # 【输入库】放置你的原始素材
│   ├── bgm.mp3            # 全局背景音乐
│   ├── Z-SIMHEI.TTF       # 字幕字体文件
│   ├── hamster/           # 视频素材库 (放 01.mp4, 02.mp4...)
│   └── prompts/           # 提示词原始模板文件
├── output/                # 【输出库】所有生成产物 (按书名分类)
│   ├── novel/             # 生成的小说文本
│   ├── tts/               # 生成的配音、分段音频及混音
│   ├── crawler/           # 生成的 SRT 字幕文件
│   └── video/             # 最终成品视频 (含字幕及水印)
├── main.py                # 命令行统一入口
├── .env                   # 私密配置文件 (需手动创建)
└── requirements.txt       # 项目依赖列表

## 环境配置
基础环境：Python 3.9+，并安装 FFmpeg 到系统路径。

### 安装依赖
pip install pydantic pydantic-settings requests pydub tencentcloud-sdk-python DrissionPage moviepy pillow numpy

# LLM 设置
NOVEL_API_KEY=你的_API_KEY
NOVEL_API_URL=你的_API_接口地址
NOVEL_STORY_THEME=故事主题(如: 仵作之死)

# 腾讯云 TTS 设置
TENCENT_SECRET_ID=你的_SECRET_ID
TENCENT_SECRET_KEY=你的_SECRET_KEY

# 自动化转录设置

TARGET_URL=https://turboscribe.ai/
BROWSER_PATH=你的浏览器可执行文件路径

#  使用步骤
请按顺序在终端执行以下命令：

1. 生成小说文本

python main.py generate-novel

2. 生成配音与混音

合成语音：python main.py tts generate

合成 BGM：python main.py tts mix

3. 生成字幕文件

python main.py transcribe

4. 合成最终视频

拼接视频：python main.py make-video --start-index 0

添加字幕：python main.py subtitle

压制水印：python main.py watermark