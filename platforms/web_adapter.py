"""
通用网页平台适配器 — 适用于任何社交平台网页版

原理说明：
    本适配器提供通用的网页自动化操作流程。
    可用于微博、B站、小红书、知乎等任何社交平台网页版。

    通过 CSS 选择器或文本定位元素，
    支持浏览、点赞、评论、私信等通用操作。

    不同平台的差异通过配置文件指定选择器。
"""

import logging
from typing import Optional, Dict
from core.platform_adapter import PlatformAdapter
from core.action_engine import ActionResult

logger = logging.getLogger(__name__)


class WebPlatformAdapter(PlatformAdapter):
    """
    通用网页平台适配器

    适用于任何有网页版的社交平台。
    通过配置文件指定各平台的选择器。
    """

    def __init__(self, accessibility_layer, config: Optional[dict] = None):
        super().__init__(accessibility_layer, config)
        # 平台选择器配置（可由子类或配置文件覆盖）
        self.selectors = {
            "like": ['[data-testid="like"]', 'button.like', '[aria-label="赞"]'],
            "comment": ['[data-testid="comment"]', 'button.comment', '[aria-label="评论"]'],
            "comment_input": ['textarea.comment-input', '[data-testid="comment-input"]', 'textarea'],
            "send": ['button.send', '[data-testid="send"]', 'button:has-text("发送")'],
            "message": ['[data-testid="message"]', 'button.message', '[aria-label="消息"]'],
            "search": ['input.search', '[data-testid="search"]', 'input[placeholder*="搜索"]'],
            "chat_input": ['textarea.chat-input', '[data-testid="chat-input"]', 'textarea'],
        }

    def get_platform_name(self) -> str:
        return "通用网页"

    def _try_selectors(self, action: str) -> ActionResult:
        """尝试多种选择器执行操作"""
        for selector in self.selectors.get(action, []):
            result = self.engine.click_by_selector(selector)
            if result == ActionResult.SUCCESS:
                return ActionResult.SUCCESS
        return ActionResult.FAILED

    def browse_feed(self, count: int = 10) -> ActionResult:
        """浏览信息流"""
        logger.info(f"浏览网页信息流，滚动 {count} 次")
        for i in range(count):
            self.engine.swipe_up()
        return ActionResult.SUCCESS

    def like_current_content(self) -> ActionResult:
        """点赞当前内容"""
        logger.info("尝试点赞")
        result = self._try_selectors("like")
        if result == ActionResult.SUCCESS:
            return ActionResult.SUCCESS

        # 回退：通过文本查找
        return self.engine.click_by_text("赞")

    def open_comments(self) -> ActionResult:
        """打开评论区"""
        logger.info("尝试打开评论区")
        result = self._try_selectors("comment")
        if result == ActionResult.SUCCESS:
            return ActionResult.SUCCESS
        return self.engine.click_by_text("评论")

    def post_comment(self, text: str) -> ActionResult:
        """发表评论"""
        logger.info(f"发表评论: '{text[:20]}...'")

        if self.open_comments() != ActionResult.SUCCESS:
            return ActionResult.FAILED

        # 找到输入框
        input_node = None
        for selector in self.selectors.get("comment_input", []):
            nodes = self.layer.find_nodes_by_selector(selector)
            if nodes:
                input_node = nodes[0]
                break

        if not input_node:
            input_node = self.engine.wait_for_text("评论", timeout_ms=5000)
            if not input_node:
                return ActionResult.FAILED

        self.engine.click_node(input_node)
        self.engine.input_text(input_node, text)
        self.engine.click_by_text("发送")

        return ActionResult.SUCCESS

    def open_private_messages(self) -> ActionResult:
        """打开私信"""
        result = self._try_selectors("message")
        if result == ActionResult.SUCCESS:
            return ActionResult.SUCCESS
        return self.engine.click_by_text("消息")

    def send_private_message(self, user: str, text: str) -> ActionResult:
        """发送私信"""
        logger.info(f"给 {user} 发送私信")

        if self.open_private_messages() != ActionResult.SUCCESS:
            return ActionResult.FAILED

        # 搜索用户
        for selector in self.selectors.get("search", []):
            nodes = self.layer.find_nodes_by_selector(selector)
            if nodes:
                self.engine.click_node(nodes[0])
                self.engine.input_text(nodes[0], user)
                self.engine._random_delay()
                break

        # 发送消息
        for selector in self.selectors.get("chat_input", []):
            nodes = self.layer.find_nodes_by_selector(selector)
            if nodes:
                self.engine.input_text(nodes[0], text)
                self.engine.click_by_text("发送")
                return ActionResult.SUCCESS

        return ActionResult.FAILED
