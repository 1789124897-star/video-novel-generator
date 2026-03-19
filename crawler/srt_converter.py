import os
import time
import logging
from pathlib import Path
from typing import Optional

from core.config import Settings
from core.paths import PathConfig
from DrissionPage import ChromiumPage, ChromiumOptions

logger = logging.getLogger(__name__)

class TurboScribeTranscriber:
    """
    TurboScribe.ai 转录服务自动化类
    """

    def __init__(self, settings: Settings, paths: PathConfig):

        self.settings = settings
        self.paths = paths
        self.url = self.settings.TARGET_URL
        self.browser_path = self.settings.BROWSER_PATH
        self.target_dir= paths.crawler_dir
        self.headless = self.settings.HEADLESS
        self.timeout = self.settings.TIMEOUT
        self.poll_interval = self.settings.POLL_INTERVAL
        os.makedirs(self.target_dir, exist_ok=True)
        self.page: Optional[ChromiumPage] = None

    def __enter__(self):
        """进入上下文时启动浏览器并导航到目标页面"""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文时关闭浏览器"""
        self.close()

    def start(self) -> None:
        """启动浏览器并导航到上传页面"""

        logger.info("初始化浏览器...")
        co = ChromiumOptions().set_browser_path(self.browser_path)
        if self.headless:
            co.set_headless()
        self.page = ChromiumPage(co)

        
        logger.info(f"正在访问: {self.url}")
        self.page.get(self.url)
        self.page.wait.load_start()
        logger.info("页面加载完成")

    def close(self) -> None:
        """关闭浏览器"""
        if self.page:
            logger.info("关闭浏览器")
            self.page.quit()

    def _click_upload_trigger(self) -> bool:
        """
        尝试点击页面上的“转录文件”或“转录您的第一个文件”按钮，以激活上传控件
        :return: 是否成功点击
        """
        keywords = ["转录文件", "转录您的第一个文件"]
        for kw in keywords:
            eles = self.page.eles(f'xpath://span[contains(text(),"{kw}")]')
            for ele in eles:
                try:
                    ele.click()
                    logger.info(f"成功点击 '{kw}' 按钮")
                    return True
                except Exception as e:
                    logger.error(f"点击失败: {e}")
                    continue
        logger.error("未找到可点击的上传触发器")
        return False

    def upload_file(self, file_path: Path) -> None:
        """
        上传本地音频/视频文件

        :param file_path: 本地文件绝对路径
        :raises FileNotFoundError: 文件不存在
        :raises Exception: 上传失败
        """
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在：{file_path}")

        logger.info(f"准备上传文件: {file_path}")

        # 点击上传触发器
        if not self._click_upload_trigger():
            logger.error("未点击上传触发器，可能上传控件已可见")

        # 查找文件上传 input 元素
        try:
            file_input = self.page.ele(
                "xpath://input[@type='file' and contains(@accept, 'audio')]",
                timeout=15
            )
        except Exception as e:
            raise Exception(f"未找到文件上传控件: {e}")

        # 输入文件路径
        try:
            file_input.input(str(file_path))
            logger.info(f"文件 '{os.path.basename(file_path)}' 已注入上传控件")
        except Exception as e:
            raise Exception(f"文件注入失败: {e}")

        # 等待文件处理
        time.sleep(6)
        logger.info("等待文件处理完成")

    def start_transcription(self) -> None:
        """点击“转录”按钮开始任务"""
        logger.info("尝试点击“转录”按钮")
        try:
            btn = self.page.ele('xpath://span[text()="转录"]')
            btn.click()
            logger.info("已点击转录按钮")
        except Exception as e:
            raise Exception(f"点击转录按钮失败: {e}")

    def wait_for_transcription_complete(self) -> None:
        """
        等待转录完成，直到“打开转录文件”按钮出现
        :raises TimeoutError: 超时未完成
        """
        logger.info("等待转录完成...")
        start_time = time.time()
        while time.time() - start_time < self.timeout:
            try:
                # 定位“打开转录文件”按钮（行内某个元素）
                row = self.page.ele('xpath://span[text()="打开转录文件"]')
                if row:
                    logger.info("转录完成，找到“打开转录文件”按钮")
                    row.click()
                    logger.debug("已点击进入转录详情页")
                    return
            except Exception:
                pass
            time.sleep(self.poll_interval)

        raise TimeoutError(f"等待转录完成超时（{self.timeout}秒）")
    
    def text_scraping(self) -> None:
        """
        采集文本
        """
        logger.info("正在采集...")
        
        groups = self.page.eles('xpath://div[contains(@class,"space-y-4")]//span[.//span[@data-start]]')

        result = []

        for group in groups:
            time_ele = group.ele('xpath:.//span[@data-timestamp]')
            content_ele = group.ele('xpath:.//span[@data-start]')

            if not time_ele or not content_ele:
                continue

            time_text = time_ele.text.strip()
            content_text = content_ele.text.strip()

            result.append(f"{time_text} {content_text}")

        final_text = "\n".join(result)

        output_path = self.paths.crawler_unprocessed_srt 
        output_path.write_text(final_text, encoding="utf-8")

        return output_path


    def transcribe(self, file_path: str) -> str:
        """
        执行完整转录流程：上传、转录、下载、移动文件

        :param file_path: 要上传的文件路径
        :return: 最终保存的 SRT 文件路径
        """
        self.upload_file(file_path)
        self.start_transcription()
        self.wait_for_transcription_complete()
        final_path = self.text_scraping()
        logger.info(f"转录完成，SRT 文件已保存至: {final_path}")
        return final_path
