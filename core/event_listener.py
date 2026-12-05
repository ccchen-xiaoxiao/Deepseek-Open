"""
事件监听器 — 检测界面状态变化

原理说明：
    自动化操作过程中，界面状态会不断变化：
    1. 弹窗出现（登录提示、验证弹窗、广告）
    2. 页面加载/跳转
    3. Toast 提示（操作成功/失败）
    4. 系统对话框（权限请求等）

    事件监听器持续监控界面变化，
    检测到特定事件后触发回调处理。

    浏览器模式：通过 Playwright 的 page.on() 事件监听
    桌面模式：通过轮询检查界面状态

    工作模式：
        浏览器模式：page.on("popup", ...) / page.on("dialog", ...)
        桌面模式：定期检查窗口控件树，检测弹窗
"""

import time
import logging
from typing import Callable, List, Optional, Dict
from dataclasses import dataclass, field
from enum import Enum

from .accessibility_layer import AccessibilityLayer, AccessibilityNode

logger = logging.getLogger(__name__)


class EventType(Enum):
    """界面事件类型"""
    POPUP_APPEARED = "popup_appeared"       # 弹窗出现
    POPUP_DISMISSED = "popup_dismissed"     # 弹窗消失
    PAGE_CHANGED = "page_changed"           # 页面切换
    TOAST_SHOWN = "toast_shown"            # Toast 提示
    LOADING_STARTED = "loading_started"    # 开始加载
    LOADING_FINISHED = "loading_finished"   # 加载完成
    VERIFICATION_REQUIRED = "verification"   # 需要验证
    UNKNOWN = "unknown"


@dataclass
class UIEvent:
    """界面事件数据结构"""
    event_type: EventType
    timestamp: float
    description: str
    nodes: List[AccessibilityNode] = field(default_factory=list)


class EventListener:
    """
    事件监听器

    职责：
    1. 持续监控当前界面状态
    2. 检测弹窗、验证提示等需要处理的界面元素
    3. 触发注册的回调函数

    使用示例：
        listener = EventListener(accessibility_layer)
        listener.on_event(EventType.POPUP_APPEARED, handle_popup)
        listener.on_event(EventType.VERIFICATION_REQUIRED, handle_verification)
        listener.start_monitoring()
    """

    def __init__(self, accessibility_layer: AccessibilityLayer, poll_interval_ms: int = 500):
        self.layer = accessibility_layer
        self.poll_interval = poll_interval_ms / 1000.0
        self._callbacks: Dict[EventType, List[Callable]] = {}
        self._last_interface_signature: Optional[str] = None
        self._monitoring = False

    def on_event(self, event_type: EventType, callback: Callable[[UIEvent], None]):
        """注册事件回调"""
        if event_type not in self._callbacks:
            self._callbacks[event_type] = []
        self._callbacks[event_type].append(callback)
        logger.debug(f"注册事件回调: {event_type.value}")

    def _get_interface_signature(self) -> str:
        """生成当前界面的签名（用于检测变化）"""
        nodes = self.layer.get_root_nodes()
        parts = []
        for node in nodes:
            if node.text:
                parts.append(f"{node.tag_name}:{node.text[:20]}")
        return "|".join(parts)

    def _detect_popup(self, nodes: List[AccessibilityNode]) -> Optional[UIEvent]:
        """
        检测弹窗

        原理：
            网页弹窗常见特征：
            1. 出现遮罩层（modal/overlay）
            2. 弹窗内容区域有特定文本（如"登录"、"确定"、"取消"）
            3. 弹窗可能有关闭按钮（X 图标或"关闭"文本）

            桌面应用弹窗常见特征：
            1. 弹出独立对话框窗口
            2. 有"确定"/"取消"按钮
            3. 有系统标准关闭按钮
        """
        popup_keywords = [
            "登录", "注册", "验证", "确定", "取消",
            "关闭", "暂不", "以后再说", "跳过",
            "同意并继续", "隐私政策", "用户协议"
        ]

        for node in nodes:
            for keyword in popup_keywords:
                if keyword in node.text and node.clickable:
                    logger.info(f"检测到弹窗: '{node.text}'")
                    return UIEvent(
                        event_type=EventType.POPUP_APPEARED,
                        timestamp=time.time(),
                        description=f"检测到弹窗: {node.text}",
                        nodes=[node]
                    )
        return None

    def _detect_verification(self, nodes: List[AccessibilityNode]) -> Optional[UIEvent]:
        """
        检测验证/安全提示

        原理：
            平台检测到自动化操作时，可能弹出验证提示：
            1. 滑块验证
            2. 短信验证码
            3. 人脸识别
            4. "操作过于频繁"提示
            5. 安全验证（拖动滑块完成拼图）
        """
        verification_keywords = [
            "验证", "拖动滑块", "拼图", "安全验证",
            "操作过于频繁", "请稍后再试", "异常操作",
            "滑块验证", "拖动下方滑块", "向右滑动"
        ]

        for node in nodes:
            for keyword in verification_keywords:
                if keyword in node.text:
                    logger.warning(f"检测到验证提示: '{node.text}'")
                    return UIEvent(
                        event_type=EventType.VERIFICATION_REQUIRED,
                        timestamp=time.time(),
                        description=f"需要验证: {node.text}",
                        nodes=[node]
                    )
        return None

    def start_monitoring(self):
        """
        开始监控界面变化

        原理：
            启动后台轮询线程，定期检查界面状态。
            检测到变化时，触发对应的事件回调。

            注意：这是一个阻塞方法，实际实现中应使用后台线程。
        """
        self._monitoring = True
        logger.info("事件监听器开始监控...")

        while self._monitoring:
            try:
                nodes = self.layer.get_root_nodes()
                current_signature = self._get_interface_signature()

                if current_signature != self._last_interface_signature:
                    logger.debug("界面发生变化")

                    popup_event = self._detect_popup(nodes)
                    if popup_event:
                        self._dispatch_event(popup_event)

                    verification_event = self._detect_verification(nodes)
                    if verification_event:
                        self._dispatch_event(verification_event)

                    self._last_interface_signature = current_signature

                time.sleep(self.poll_interval)

            except Exception as e:
                logger.error(f"监控异常: {e}")
                time.sleep(1)

    def stop_monitoring(self):
        """停止监控"""
        self._monitoring = False
        logger.info("事件监听器已停止")

    def _dispatch_event(self, event: UIEvent):
        """分发事件到注册的回调"""
        callbacks = self._callbacks.get(event.event_type, [])
        for callback in callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"事件回调执行失败: {e}")


def dismiss_popup_handler(event: UIEvent, action_engine):
    """
    弹窗处理回调 — 自动关闭弹窗

    原理：
        检测到弹窗后，查找关闭按钮并点击。
        常见关闭方式：
        1. 点击"关闭"文本按钮
        2. 点击"暂不"或"以后再说"按钮
        3. 点击弹窗外的遮罩区域
        4. 发送 ESC 键
    """
    logger.info(f"处理弹窗: {event.description}")

    for node in event.nodes:
        if any(kw in node.text for kw in ["关闭", "暂不", "以后再说", "取消", "跳过"]):
            action_engine.click_node(node)
            logger.info(f"已关闭弹窗: '{node.text}'")
            return

    # 尝试通过 action_engine 的 close_popup 关闭
    action_engine.close_popup()
    logger.info("已通过通用方式关闭弹窗")
