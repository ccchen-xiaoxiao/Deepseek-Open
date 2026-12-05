"""
动作引擎 — 封装原子操作和复合操作

原理说明：
    动作引擎是自动化框架的执行层，负责将高级指令（如"点赞"、"评论"）
    转换为底层的原子操作（点击、滑动、输入）。

    设计模式：命令模式（Command Pattern）
    - 每个原子操作是一个命令对象
    - 动作引擎按顺序执行命令序列
    - 支持操作队列和重试机制

    关键设计考量：
    1. 操作间隔：模拟人类操作节奏，避免被检测为机器人
    2. 重试机制：网络波动或界面延迟时自动重试
    3. 操作日志：记录每个操作，便于调试和审计
    4. 双模式支持：同时支持浏览器模式和桌面模式
"""

import time
import random
import logging
from typing import Optional, Callable, List
from dataclasses import dataclass, field
from enum import Enum

from .accessibility_layer import AccessibilityLayer, AccessibilityNode

logger = logging.getLogger(__name__)


class ActionResult(Enum):
    """操作结果枚举"""
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


@dataclass
class ActionContext:
    """操作上下文 — 保存操作过程中的状态信息"""
    target_node: Optional[AccessibilityNode] = None
    start_time: float = 0.0
    end_time: float = 0.0
    retry_count: int = 0
    result: ActionResult = ActionResult.SUCCESS
    error_message: str = ""


class ActionEngine:
    """
    动作引擎

    职责：
    1. 执行原子操作（点击、滑动、输入）
    2. 管理操作队列和顺序
    3. 添加随机延迟模拟人类行为
    4. 记录操作日志

    使用示例：
        engine = ActionEngine(accessibility_layer)
        engine.click_node(node)
        engine.swipe_up()
        engine.input_and_submit(text)
    """

    def __init__(self, accessibility_layer: AccessibilityLayer, config: Optional[dict] = None):
        """
        初始化动作引擎

        参数:
            accessibility_layer: 无障碍层实例（浏览器或桌面）
            config: 配置字典，可包含：
                - min_delay: 操作间最小延迟（秒）
                - max_delay: 操作间最大延迟（秒）
                - max_retries: 最大重试次数
                - retry_delay: 重试间隔（秒）
        """
        self.layer = accessibility_layer
        self.config = config or {}
        self.min_delay = self.config.get('min_delay', 0.5)
        self.max_delay = self.config.get('max_delay', 2.0)
        self.max_retries = self.config.get('max_retries', 3)
        self.retry_delay = self.config.get('retry_delay', 1.0)
        self._action_log: List[ActionContext] = []

    def _random_delay(self):
        """
        生成随机延迟，模拟人类操作节奏

        原理：
            自动化脚本如果操作间隔完全固定（如每步 1 秒），
            很容易被行为分析系统识别为机器人。
            加入随机延迟后，操作模式更接近人类行为。
        """
        delay = random.uniform(self.min_delay, self.max_delay)
        logger.debug(f"等待 {delay:.2f}s（随机延迟）")
        time.sleep(delay)

    def _execute_with_retry(self, operation: Callable, context: ActionContext) -> ActionResult:
        """带重试机制的操作执行"""
        context.start_time = time.time()

        for attempt in range(self.max_retries + 1):
            try:
                success = operation()
                if success:
                    context.end_time = time.time()
                    context.result = ActionResult.SUCCESS
                    self._action_log.append(context)
                    return ActionResult.SUCCESS
                else:
                    logger.warning(f"操作失败（第 {attempt + 1} 次），等待重试...")
            except Exception as e:
                logger.warning(f"操作异常（第 {attempt + 1} 次）: {e}")

            if attempt < self.max_retries:
                time.sleep(self.retry_delay)
                context.retry_count += 1

        context.end_time = time.time()
        context.result = ActionResult.FAILED
        self._action_log.append(context)
        return ActionResult.FAILED

    def click_node(self, node: AccessibilityNode) -> ActionResult:
        """点击指定节点"""
        context = ActionContext(target_node=node)

        def do_click():
            logger.info(f"点击节点: text='{node.text}' at {node.center}")
            return self.layer.click_element(node)

        result = self._execute_with_retry(do_click, context)
        if result == ActionResult.SUCCESS:
            self._random_delay()
        return result

    def click_by_text(self, text: str) -> ActionResult:
        """通过文本查找并点击节点"""
        nodes = self.layer.find_nodes_by_text(text)
        if not nodes:
            logger.warning(f"未找到文本 '{text}' 对应的节点")
            return ActionResult.FAILED

        target = next((n for n in nodes if n.clickable), nodes[0])
        return self.click_node(target)

    def click_by_selector(self, selector: str) -> ActionResult:
        """通过 CSS 选择器查找并点击"""
        nodes = self.layer.find_nodes_by_selector(selector)
        if not nodes:
            logger.warning(f"未找到选择器 '{selector}' 对应的节点")
            return ActionResult.FAILED
        return self.click_node(nodes[0])

    def swipe_up(self, start_ratio: float = 0.8, end_ratio: float = 0.2) -> ActionResult:
        """
        向上滑动（浏览下一页内容）

        原理：
            计算屏幕高度的比例坐标，执行从下到上的滑动手势。
        """
        import platform as _platform
        if _platform.system() == "Windows":
            screen_height = 1080  # 默认值，实际应从系统获取
        else:
            screen_height = 1080

        screen_width = 1920

        start_x = screen_width // 2
        start_y = int(screen_height * start_ratio)
        end_x = screen_width // 2
        end_y = int(screen_height * end_ratio)

        logger.info(f"向上滑动: ({start_x},{start_y}) -> ({end_x},{end_y})")
        success = self.layer.swipe(start_x, start_y, end_x, end_y)

        if success:
            self._random_delay()

        return ActionResult.SUCCESS if success else ActionResult.FAILED

    def scroll_to_bottom(self) -> ActionResult:
        """滚动到页面底部（网页模式常用）"""
        try:
            self.layer.page.mouse.wheel(0, 500)  # Playwright scroll
            self._random_delay()
            return ActionResult.SUCCESS
        except AttributeError:
            # 桌面模式：模拟滚动
            return self.swipe_up()

    def input_text(self, node: AccessibilityNode, text: str) -> ActionResult:
        """在指定节点输入文本"""
        context = ActionContext(target_node=node)

        def do_input():
            x, y = node.center
            logger.info(f"输入文本: '{text[:20]}...' at ({x}, {y})")
            return self.layer.input_text(x, y, text)

        result = self._execute_with_retry(do_input, context)
        if result == ActionResult.SUCCESS:
            self._random_delay()
        return result

    def fill_input(self, selector: str, text: str) -> ActionResult:
        """
        通过选择器定位输入框并填写文本

        浏览器模式：page.fill(selector, text)
        桌面模式：通过坐标输入
        """
        nodes = self.layer.find_nodes_by_selector(selector)
        if not nodes:
            logger.warning(f"未找到输入框: {selector}")
            return ActionResult.FAILED
        return self.input_text(nodes[0], text)

    def wait_for_text(self, text: str, timeout_ms: int = 5000) -> Optional[AccessibilityNode]:
        """等待指定文本出现"""
        logger.info(f"等待文本 '{text}' 出现（超时 {timeout_ms}ms）")
        return self.layer.wait_for_text(text, timeout_ms)

    def close_popup(self) -> ActionResult:
        """关闭当前弹窗"""
        logger.info("尝试关闭弹窗")
        if self.layer.close_popup():
            self._random_delay()
            return ActionResult.SUCCESS
        return ActionResult.FAILED

    def get_action_log(self) -> List[ActionContext]:
        """获取操作日志"""
        return self._action_log.copy()
