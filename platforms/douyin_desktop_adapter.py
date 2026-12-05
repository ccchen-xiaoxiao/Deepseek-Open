"""
抖音桌面版适配器 — 针对抖音 PC 客户端

原理说明：
    抖音桌面版（电脑版）是一个 Windows 桌面应用。
    与网页版的主要区别：
    1. 桌面版通过系统窗口控件操控（pywinauto）
    2. 桌面版的 UI 布局与网页版不同
    3. 桌面版可能有更多的系统级弹窗

    抖音桌面版的界面结构（简化）：
    - 左侧导航栏：首页、关注、推荐、同城
    - 主界面：视频流
    - 右侧操作栏：点赞、评论、分享
    - 底部：评论输入框

    自动化操作通过 DesktopAccessibilityLayer 实现：
    1. 启动抖音桌面版
    2. 连接到应用窗口
    3. 通过控件树定位 UI 元素
    4. 执行点击、输入等操作

⚠️ 重要声明：
    本文件仅用于教学目的，展示桌面应用自动化的实现方式。
    实际部署需要遵守抖音用户协议。
"""

import logging
from typing import Optional
from core.platform_adapter import PlatformAdapter
from core.accessibility_layer import AccessibilityNode
from core.action_engine import ActionResult

logger = logging.getLogger(__name__)


class DouyinDesktopAdapter(PlatformAdapter):
    """
    抖音桌面版适配器

    针对抖音 PC 客户端的自动化操作。
    通过 pywinauto/pyautogui 操控桌面应用窗口。
    """

    def get_platform_name(self) -> str:
        return "抖音桌面版"

    def browse_feed(self, count: int = 10) -> ActionResult:
        """
        浏览视频流

        原理：
            抖音桌面版主界面是垂直滑动切换视频。
            通过 pyautogui 模拟鼠标滚轮或滑动手势。
        """
        logger.info(f"开始浏览抖音桌面版信息流，滑动 {count} 次")

        for i in range(count):
            logger.info(f"第 {i + 1}/{count} 次滑动")
            result = self.engine.swipe_up()
            if result != ActionResult.SUCCESS:
                logger.warning(f"第 {i + 1} 次滑动失败")
                continue

        return ActionResult.SUCCESS

    def like_current_video(self) -> ActionResult:
        """
        点赞当前视频

        原理：
            1. 在控件树中查找点赞按钮
            2. 抖音桌面版的点赞按钮可能是图标按钮（无文本）
            3. 通过控件位置（右侧操作栏）辅助定位
        """
        logger.info("尝试点赞当前视频")

        # 抖音桌面版点赞按钮通常没有文本
        # 通过控件类名或位置定位
        nodes = self.layer.find_nodes_by_selector("Button")
        for node in nodes:
            # 筛选右侧操作栏区域的按钮
            left, top, right, bottom = node.bounds
            if right > 1500:  # 屏幕右侧区域（需根据实际分辨率调整）
                logger.info(f"找到可能的点赞按钮 at {node.bounds}")
                return self.engine.click_node(node)

        logger.warning("未找到点赞按钮")
        return ActionResult.FAILED

    def open_comments(self) -> ActionResult:
        """打开评论区"""
        logger.info("尝试打开评论区")

        # 抖音桌面版评论按钮通常有评论数文本
        nodes = self.layer.find_nodes_by_text("评论")
        if nodes:
            return self.engine.click_node(nodes[0])

        logger.warning("未找到评论按钮")
        return ActionResult.FAILED

    def post_comment(self, text: str) -> ActionResult:
        """
        发表评论

        原理：
            1. 打开评论区
            2. 点击评论输入框
            3. 输入评论文本
            4. 点击发送按钮
        """
        logger.info(f"准备发表评论: '{text[:20]}...'")

        if self.open_comments() != ActionResult.SUCCESS:
            return ActionResult.FAILED

        # 找到输入框
        input_node = self.engine.wait_for_text("评论", timeout_ms=5000)
        if not input_node:
            return ActionResult.FAILED

        self.engine.click_node(input_node)
        self.engine.input_text(input_node, text)
        self.engine.click_by_text("发送")

        return ActionResult.SUCCESS

    def open_private_messages(self) -> ActionResult:
        """打开私信列表"""
        logger.info("尝试打开私信列表")
        return self.engine.click_by_text("消息")

    def send_private_message(self, user: str, text: str) -> ActionResult:
        """
        发送私信

        原理：
            1. 打开私信列表
            2. 搜索用户
            3. 进入聊天
            4. 发送消息
        """
        logger.info(f"准备给 {user} 发送私信")

        if self.open_private_messages() != ActionResult.SUCCESS:
            return ActionResult.FAILED

        # 搜索用户
        search_node = self.engine.wait_for_text("搜索", timeout_ms=3000)
        if search_node:
            self.engine.click_node(search_node)
            self.engine.input_text(search_node, user)
            self.engine._random_delay()

        # 发送消息
        chat_input = self.engine.wait_for_text("发消息", timeout_ms=5000)
        if chat_input:
            self.engine.input_text(chat_input, text)
            self.engine.click_by_text("发送")

        return ActionResult.SUCCESS

    def setup_popup_handler(self):
        """抖音桌面版特有的弹窗处理"""
        from core.event_listener import dismiss_popup_handler, EventType

        self.listener.on_event(EventType.POPUP_APPEARED,
                               lambda e: dismiss_popup_handler(e, self.engine))
