"""
抖音平台适配器 — 针对抖音网页版（douyin.com）

原理说明：
    抖音网页版（www.douyin.com）的界面结构（简化）：
    - 主界面：视频流（竖屏滑动切换，与 APP 类似）
    - 顶部导航：搜索框、关注/推荐/同城切换
    - 视频右侧：头像、点赞、评论、分享、收藏
    - 评论区：底部弹出半屏面板
    - 私信：右上角消息图标进入

    网页版与 APP 的主要区别：
    1. 网页版通过 DOM 操控，APP 通过无障碍节点操控
    2. 网页版有浏览器地址栏，APP 没有
    3. 网页版可能有更多弹窗（cookie 提示、登录引导）

    自动化操作流程示例（点赞）：
    1. 定位视频右侧的点赞按钮（data-e2e="like" 或类似属性）
    2. 执行点击操作
    3. 等待动画完成

    自动化操作流程示例（发表评论）：
    1. 点击评论按钮打开评论区
    2. 等待评论区加载
    3. 点击评论输入框
    4. 输入评论文本
    5. 点击发送按钮
    6. 关闭评论区

⚠️ 重要声明：
    本文件仅用于教学目的，展示平台适配器的实现方式。
    实际部署需要遵守抖音用户协议。
    抖音用户协议通常禁止使用自动化脚本。
"""

import logging
from typing import Optional
from core.platform_adapter import PlatformAdapter
from core.accessibility_layer import AccessibilityLayer, AccessibilityNode
from core.action_engine import ActionResult

logger = logging.getLogger(__name__)


class DouyinWebAdapter(PlatformAdapter):
    """
    抖音网页版适配器

    针对 www.douyin.com 的自动化操作。
    通过 Playwright 操控浏览器页面 DOM。
    """

    def get_platform_name(self) -> str:
        return "抖音网页版"

    def browse_feed(self, count: int = 10) -> ActionResult:
        """
        浏览视频流

        原理：
            抖音网页版主界面是垂直滑动切换视频。
            通过鼠标滚轮或滑动手势实现"下一个视频"。
            count 控制滑动次数。

        参数:
            count: 滑动次数
        """
        logger.info(f"开始浏览抖音网页版信息流，滚动 {count} 次")

        for i in range(count):
            logger.info(f"第 {i + 1}/{count} 次滚动")
            # 网页版使用鼠标滚轮滚动
            result = self.engine.swipe_up()

            if result != ActionResult.SUCCESS:
                logger.warning(f"第 {i + 1} 次滚动失败，继续尝试")
                continue

        return ActionResult.SUCCESS

    def like_current_video(self) -> ActionResult:
        """
        点赞当前视频

        原理：
            1. 在当前界面查找点赞按钮
            2. 抖音网页版的点赞按钮通常有特定属性：
               - data-e2e="like" 或类似属性
               - 或通过文本/图标定位
            3. 执行点击

        注意：
            抖音网页版 UI 结构会随版本更新变化，
            实际实现需要根据当前版本调试选择器。
        """
        logger.info("尝试点赞当前视频")

        # 尝试多种定位方式（抖音网页版可能使用不同属性）
        selectors = [
            '[data-e2e="like"]',           # 常见属性
            '[data-e2e="digg"]',           # 备用属性
            'button.like-btn',              # class 定位
            'svg[aria-label="赞"]',         # SVG 图标定位
        ]

        for selector in selectors:
            result = self.engine.click_by_selector(selector)
            if result == ActionResult.SUCCESS:
                logger.info(f"点赞成功（选择器: {selector}）")
                return ActionResult.SUCCESS

        # 回退：通过文本查找
        nodes = self.layer.find_nodes_by_text("赞")
        if nodes:
            return self.engine.click_node(nodes[0])

        logger.warning("未找到点赞按钮")
        return ActionResult.FAILED

    def open_comments(self) -> ActionResult:
        """
        打开评论区

        原理：
            1. 查找评论按钮节点
            2. 执行点击打开评论区
            3. 等待评论区加载完成
        """
        logger.info("尝试打开评论区")

        selectors = [
            '[data-e2e="comment"]',
            'button.comment-btn',
            '[data-e2e="video-comment"]',
        ]

        for selector in selectors:
            result = self.engine.click_by_selector(selector)
            if result == ActionResult.SUCCESS:
                # 等待评论区加载
                self.engine.wait_for_text("评论", timeout_ms=3000)
                return ActionResult.SUCCESS

        # 回退：通过文本查找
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

        参数:
            text: 评论内容
        """
        logger.info(f"准备发表评论: '{text[:20]}...'")

        # 步骤1：打开评论区
        open_result = self.open_comments()
        if open_result != ActionResult.SUCCESS:
            return open_result

        # 步骤2：找到输入框
        input_selectors = [
            'textarea.comment-input',
            '[data-e2e="comment-input"]',
            'input.comment-textarea',
        ]
        input_node = None
        for selector in input_selectors:
            nodes = self.layer.find_nodes_by_selector(selector)
            if nodes:
                input_node = nodes[0]
                break

        if not input_node:
            # 回退：通过文本查找
            input_node = self.engine.wait_for_text("说点什么...", timeout_ms=5000)
            if not input_node:
                logger.warning("未找到评论输入框")
                return ActionResult.FAILED

        # 步骤3：点击输入框并输入
        click_result = self.engine.click_node(input_node)
        if click_result != ActionResult.SUCCESS:
            return click_result

        input_result = self.engine.input_text(input_node, text)
        if input_result != ActionResult.SUCCESS:
            return input_result

        # 步骤4：点击发送按钮
        send_selectors = [
            'button.send-btn',
            '[data-e2e="send-comment"]',
            'button:has-text("发送")',
        ]
        for selector in send_selectors:
            result = self.engine.click_by_selector(selector)
            if result == ActionResult.SUCCESS:
                logger.info("评论发表成功")
                return ActionResult.SUCCESS

        # 回退：通过文本查找发送按钮
        send_result = self.engine.click_by_text("发送")
        if send_result == ActionResult.SUCCESS:
            logger.info("评论发表成功")
            return ActionResult.SUCCESS

        logger.warning("发送按钮点击失败")
        return ActionResult.FAILED

    def open_private_messages(self) -> ActionResult:
        """
        打开私信列表

        原理：
            点击右上角的消息图标进入私信列表。
        """
        logger.info("尝试打开私信列表")

        selectors = [
            '[data-e2e="message"]',
            'button.message-btn',
            'a[href*="message"]',
        ]

        for selector in selectors:
            result = self.engine.click_by_selector(selector)
            if result == ActionResult.SUCCESS:
                return ActionResult.SUCCESS

        return self.engine.click_by_text("消息")

    def send_private_message(self, user: str, text: str) -> ActionResult:
        """
        发送私信

        原理：
            1. 打开私信列表
            2. 搜索/查找目标用户
            3. 进入聊天界面
            4. 输入并发送消息

        参数:
            user: 接收者用户名
            text: 消息内容
        """
        logger.info(f"准备给 {user} 发送私信")

        # 步骤1：打开私信
        open_result = self.open_private_messages()
        if open_result != ActionResult.SUCCESS:
            return open_result

        # 步骤2：搜索用户
        search_selectors = [
            'input.search-input',
            '[data-e2e="search"]',
            'input[placeholder*="搜索"]',
        ]
        for selector in search_selectors:
            nodes = self.layer.find_nodes_by_selector(selector)
            if nodes:
                self.engine.click_node(nodes[0])
                self.engine.input_text(nodes[0], user)
                self.engine._random_delay()
                break

        # 步骤3：进入聊天并发送
        chat_input_selectors = [
            'textarea.chat-input',
            '[data-e2e="chat-input"]',
        ]
        for selector in chat_input_selectors:
            nodes = self.layer.find_nodes_by_selector(selector)
            if nodes:
                self.engine.input_text(nodes[0], text)
                self.engine.click_by_text("发送")
                return ActionResult.SUCCESS

        return ActionResult.FAILED

    def setup_popup_handler(self):
        """
        抖音网页版特有的弹窗处理

        常见弹窗：
        - 登录提示弹窗（"登录后评论"等）
        - Cookie 同意弹窗
        - 功能引导弹窗
        - 隐私政策弹窗
        - 广告弹窗
        """
        from core.event_listener import dismiss_popup_handler, EventType

        self.listener.on_event(EventType.POPUP_APPEARED,
                               lambda e: dismiss_popup_handler(e, self.engine))
